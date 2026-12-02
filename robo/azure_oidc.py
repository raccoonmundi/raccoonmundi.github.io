#!/usr/bin/env python3
"""Login do robô no Azure sem senha (mudança 69, segurança item 3).

O GitHub entrega ao job "banco" um token que prova "sou o ambiente banco do repositório raccoonmundi.github.io"
(OIDC, permissão id-token). O Entra troca esse token por tokens do aplicativo raccoonmundi-robo, graças à
credencial federada criada no portal. Nenhuma senha fica guardada no GitHub.

Com esses tokens o robô:
  - entra no banco (escopo https://database.windows.net/.default);
  - abre uma regra no firewall do servidor só com o IP dele, durante a carga, e apaga no fim
    (escopo https://management.azure.com/.default; papel "SQL Security Manager" no servidor).

Usa só a biblioteca padrão do Python (menos dependências de terceiros no job que mexe no banco).
Variáveis: AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID, AZURE_GRUPO, AZURE_SQL_SERVIDOR.
Nada daqui imprime IP, nome do servidor ou token (os logs do repositório são públicos).
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

ESCOPO_BANCO = "https://database.windows.net/.default"
ESCOPO_ARM = "https://management.azure.com/.default"
API_FIREWALL = "2021-11-01"
PREFIXO_REGRA = "robo-github-"


def configurado():
    return all(os.environ.get(v) for v in ("AZURE_CLIENT_ID", "AZURE_TENANT_ID", "ACTIONS_ID_TOKEN_REQUEST_URL"))


def _pedir(url, metodo="GET", dados=None, cabecalhos=None, tentativas=3):
    corpo = None
    cab = dict(cabecalhos or {})
    if isinstance(dados, dict) and cab.get("Content-Type") == "application/x-www-form-urlencoded":
        corpo = urllib.parse.urlencode(dados).encode()
    elif dados is not None:
        corpo = json.dumps(dados).encode()
        cab.setdefault("Content-Type", "application/json")
    for t in range(1, tentativas + 1):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=corpo, method=metodo, headers=cab),
                                        timeout=60) as r:
                texto = r.read().decode()
                return json.loads(texto) if texto.strip() else {}
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and t < tentativas:
                time.sleep(5 * t)
                continue
            detalhe = e.read().decode(errors="replace")[:300]
            raise RuntimeError(f"HTTP {e.code} em {urllib.parse.urlsplit(url).netloc}: {detalhe}") from None
        except urllib.error.URLError:
            if t < tentativas:
                time.sleep(5 * t)
                continue
            raise


def token_github():
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=" + urllib.parse.quote("api://AzureADTokenExchange")
    return _pedir(url, cabecalhos={"Authorization": "bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})["value"]


def token_entra(escopo):
    r = _pedir(f"https://login.microsoftonline.com/{os.environ['AZURE_TENANT_ID']}/oauth2/v2.0/token", "POST", {
        "client_id": os.environ["AZURE_CLIENT_ID"],
        "scope": escopo,
        "grant_type": "client_credentials",
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": token_github(),
    }, {"Content-Type": "application/x-www-form-urlencoded"})
    return r["access_token"]


def ip_publico():
    for url in ("https://api.ipify.org", "https://ifconfig.me/ip", "https://icanhazip.com"):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                ip = r.read().decode().strip()
            partes = ip.split(".")
            if len(partes) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in partes):
                return ip
        except (urllib.error.URLError, OSError, ValueError):
            continue
    raise RuntimeError("não deu para descobrir o IP do robô")


class Firewall:
    """Regra temporária com o IP do robô: abre ao entrar, apaga ao sair (e apaga sobras de rodadas que morreram)."""

    def __init__(self):
        servidor = os.environ["AZURE_SQL_SERVIDOR"].split(".")[0]
        self.base = (f"https://management.azure.com/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}"
                     f"/resourceGroups/{os.environ['AZURE_GRUPO']}/providers/Microsoft.Sql/servers/{servidor}"
                     "/firewallRules")
        self.nome = PREFIXO_REGRA + os.environ.get("GITHUB_RUN_ID", str(int(time.time())))
        self.cab = None

    def _url(self, nome=""):
        return f"{self.base}{'/' + nome if nome else ''}?api-version={API_FIREWALL}"

    def __enter__(self):
        self.cab = {"Authorization": "Bearer " + token_entra(ESCOPO_ARM)}
        for regra in _pedir(self._url(), cabecalhos=self.cab).get("value", []):
            if regra["name"].startswith(PREFIXO_REGRA) and regra["name"] != self.nome:
                _pedir(self._url(regra["name"]), "DELETE", cabecalhos=self.cab)
                print("Firewall: regra temporária de uma rodada anterior apagada.")
        ip = ip_publico()
        _pedir(self._url(self.nome), "PUT", {"properties": {"startIpAddress": ip, "endIpAddress": ip}}, self.cab)
        print("Firewall: regra temporária com o IP do robô criada.")
        return self

    def __exit__(self, *_):
        try:
            _pedir(self._url(self.nome), "DELETE", cabecalhos=self.cab)
            print("Firewall: regra temporária apagada.")
        except Exception as e:  # a próxima carga apaga a sobra
            print(f"Firewall: não deu para apagar a regra temporária agora ({type(e).__name__}); "
                  "a próxima carga apaga.")
        return False
