#!/usr/bin/env python3
"""Gera uma amostra anonimizada a partir da exportação de oportunidades do CRM atual.

Uso:
    python3 anonimizar.py ENTRADA.xlsx SAIDA.xlsx [--linhas N]

A chave secreta vem da variável de ambiente ANON_CHAVE (ou do arquivo .chave ao lado deste script).
A chave NUNCA vai para o repositório: com a mesma chave, o mesmo valor vira sempre o mesmo código,
então duplicadas continuam aparecendo na amostra, mas ninguém volta ao dado original.

Regras:
- Colunas que não estão em REGRAS são descartadas (padrão seguro).
- Nomes, e-mails, telefones, CNPJ e CPF viram códigos estáveis.
- Telefone mantém o DDD (serve para descobrir a UF) e marca se é inválido.
- CNPJ marca se é inválido ou se perdeu o zero à esquerda.
- Valores em dinheiro são multiplicados por um fator secreto (mantém proporções, esconde os valores reais).
- Textos livres são removidos; fica só "sim"/"não" dizendo se estavam preenchidos.
- No fim, uma verificação procura e-mails e sequências de números da base original na saída.
  Se achar qualquer um, o arquivo de saída é apagado e o script para com erro.
"""
import argparse
import hashlib
import hmac
import os
import re
import sys

import pandas as pd

AQUI = os.path.dirname(os.path.abspath(__file__))

GENERICOS = {"gmail.com", "hotmail.com", "outlook.com", "yahoo.com", "yahoo.com.br",
             "live.com", "icloud.com", "uol.com.br", "bol.com.br", "terra.com.br"}

DDDS_VALIDOS = {str(d) for d in (
    list(range(11, 20)) + [21, 22, 24, 27, 28] + list(range(31, 36)) + [37, 38] +
    list(range(41, 47)) + [47, 48, 49, 51, 53, 54, 55] + list(range(61, 70)) +
    [71, 73, 74, 75, 77, 79] + list(range(81, 90)) + list(range(91, 100)))}

# coluna -> regra
REGRAS = {
    # oportunidade
    "Link": "codigo:OPP", "Hash": "codigo:HSH", "Titulo": "codigo:TIT",
    "Funil": "manter", "Etapa": "manter", "Lead-Timing da etapa": "manter", "Lead-Timing": "manter",
    "Status": "manter", "Situação": "manter", "Origem": "manter", "Tags": "manter",
    "Data de cadastro": "manter", "Data de fechamento": "manter", "Previsão de fechamento": "manter",
    "Temperatura": "manter", "Probabilidade de fechamento": "manter", "(MP) Motivo de perda": "manter",
    "Valor de P&S": "valor", "Valor de MRR": "valor",
    "Descrição": "texto", "Observações": "texto", "(MP) Comentário": "texto", "Notas": "texto",
    # dono
    "Dono da oportunidade": "dono_email", "Nome do dono da oportunidade": "dono_nome",
    # empresa
    "Nome fantasia (Empresa)": "codigo:EMP", "Razão social (Empresa)": "codigo:RAZ",
    "CNPJ (Empresa)": "cnpj", "Capital social (Empresa)": "valor",
    "Endereço - Cidade (Empresa)": "manter", "Endereço - Estado (UF) (Empresa)": "manter",
    "Segmento (Empresa)": "manter", "E-mail de contato (Empresa)": "email",
    "Telefones (Empresa)": "telefone", "Website (Empresa)": "codigo:SITE",
    "Regiões (Empresa)": "manter", "Microregiões (Empresa)": "manter",
    # pessoa
    "Nome completo (Pessoa)": "codigo:PES", "E-mail (Pessoa)": "email", "Telefone (Pessoa)": "telefone",
    "Telefone/celular": "telefone", "CPF": "cpf",
    "Regiões (Pessoa)": "manter", "Microrregiões (Pessoa)": "manter",
    # qualificação e ganho
    "Medida do local": "manter", "Item de interesse": "manter", "Linha de interesse": "manter",
    "Espaço do cliente": "manter", "Número de Alunos": "manter", "Cliente Isaac": "manter",
    "Segmento": "manter", "Endereço de Entrega (Completo)": "texto",
    "N° PEDIDO OMIE": "codigo:PED", "Data do faturamento pedido Omie": "manter",
    "Código material": "manter", "Descrição do material": "manter",
    "Custo do transporte": "valor", "Custo do produto": "valor", "Valor da mensalidade": "valor",
    # marketing: só o essencial
    "utm_source": "manter", "utm_medium": "manter", "utm_campaign": "manter",
    "primeira_mensagem": "texto", "Comentário do cliente (se houver)": "texto",
}


def carregar_chave():
    k = os.environ.get("ANON_CHAVE")
    if not k:
        p = os.path.join(AQUI, ".chave")
        if os.path.exists(p):
            k = open(p).read().strip()
    if not k or len(k) < 16:
        sys.exit("ERRO: defina ANON_CHAVE (16+ caracteres) ou crie o arquivo .chave. Ele não vai para o GitHub.")
    return k.encode()


class Anonimizador:
    def __init__(self, chave):
        self.chave = chave
        self.donos = {}
        h = hmac.new(chave, b"fator-valor", hashlib.sha256).digest()
        self.fator = 0.7 + (int.from_bytes(h[:4], "big") / 2**32) * 0.6  # entre 0,7 e 1,3
        self.sensiveis = set()  # valores originais para a verificação final

    def cod(self, prefixo, valor_normalizado):
        d = hmac.new(self.chave, f"{prefixo}|{valor_normalizado}".encode(), hashlib.sha256).hexdigest()
        return f"{prefixo}-{d[:8]}"

    @staticmethod
    def vazio(v):
        return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""

    @staticmethod
    def partes(v):
        return [p.strip() for p in re.split(r"[,;/]", str(v)) if p.strip()]

    def guardar(self, v):
        s = str(v).strip()
        self.sensiveis.add(s.lower())
        dig = re.sub(r"\D", "", s)
        if len(dig) >= 8:
            self.sensiveis.add(dig)

    def codigo(self, v, prefixo):
        if self.vazio(v):
            return None
        self.guardar(v)
        norm = re.sub(r"\s+", " ", str(v)).strip().lower()
        return self.cod(prefixo, norm)

    def telefone(self, v):
        if self.vazio(v):
            return None
        saida = []
        for p in self.partes(v):
            self.guardar(p)
            d = re.sub(r"\D", "", p)
            if d.startswith("55") and len(d) >= 12:
                d = d[2:]
            d = d.lstrip("0")
            ddd = d[:2]
            ok = len(d) in (10, 11) and ddd in DDDS_VALIDOS
            c = self.cod("TEL", d)
            saida.append(f"({ddd}) {c}" if ok else f"[inválido] {c}")
        return ", ".join(saida)

    @staticmethod
    def cnpj_valido(d):
        if len(d) != 14 or len(set(d)) == 1:
            return False
        def dv(base, pesos):
            s = sum(int(a) * b for a, b in zip(base, pesos)) % 11
            return "0" if s < 2 else str(11 - s)
        p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        p2 = [6] + p1
        return d[12] == dv(d[:12], p1) and d[13] == dv(d[:13], p2)

    def cnpj(self, v):
        if self.vazio(v):
            return None
        self.guardar(v)
        d = re.sub(r"\D", "", str(v).split(".")[0] if re.fullmatch(r"\d+\.0", str(v)) else str(v))
        marca = ""
        if len(d) == 13:
            d = d.zfill(14)
            marca = "[zero perdido] "
        c = self.cod("CNPJ", d)
        if not self.cnpj_valido(d):
            return f"[inválido] {c}"
        return marca + c

    def cpf(self, v):
        if self.vazio(v):
            return None
        self.guardar(v)
        d = re.sub(r"\D", "", str(v))
        c = self.cod("CPF", d)
        return c if len(d) == 11 else f"[inválido] {c}"

    def email(self, v):
        if self.vazio(v):
            return None
        saida = []
        for p in self.partes(v):
            self.guardar(p)
            e = p.lower()
            if "@" not in e:
                saida.append(f"[inválido] {self.cod('MAIL', e)}")
                continue
            local, dom = e.rsplit("@", 1)
            dom_saida = dom if dom in GENERICOS else f"{self.cod('DOM', dom).lower()}.exemplo"
            saida.append(f"{self.cod('M', local).lower()}@{dom_saida}")
        return ", ".join(saida)

    def dono_nome(self, v):
        if self.vazio(v):
            return None
        self.guardar(v)
        k = str(v).strip().lower()
        if k not in self.donos:
            self.donos[k] = len(self.donos) + 1
        return f"Vendedor {self.donos[k]:02d}"

    def valor(self, v):
        if self.vazio(v):
            return None
        try:
            return round(float(v) * self.fator, 2)
        except (TypeError, ValueError):
            return None

    def texto(self, v):
        return "não" if self.vazio(v) else "sim"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("saida")
    ap.add_argument("--linhas", type=int, default=0, help="limitar a amostra a N linhas (0 = todas)")
    a = ap.parse_args()

    an = Anonimizador(carregar_chave())
    df = pd.read_excel(a.entrada, dtype=object)
    if a.linhas:
        df = df.head(a.linhas)

    out = pd.DataFrame(index=df.index)
    descartadas, relatorio = [], []
    for col in df.columns:
        regra = REGRAS.get(col)
        if regra is None:
            descartadas.append(col)
            continue
        s = df[col]
        if regra == "manter":
            out[col] = s
        elif regra.startswith("codigo:"):
            out[col] = s.map(lambda v, p=regra.split(":")[1]: an.codigo(v, p))
        elif regra == "texto":
            out[f"{col} (preenchido)"] = s.map(an.texto)
        elif regra == "dono_email":
            continue  # tratado depois, pelo nome do dono da mesma linha
        else:
            out[col] = s.map(getattr(an, regra))
        relatorio.append(f"{col}: {regra}")

    if "Dono da oportunidade" in df.columns:
        if "Nome do dono da oportunidade" in out.columns:
            out["Dono da oportunidade"] = out["Nome do dono da oportunidade"].map(
                lambda n: None if an.vazio(n) else n.lower().replace(" ", "") + "@exemplo.com")
        for v in df["Dono da oportunidade"].dropna():
            an.guardar(v)

    # verificação de vazamento: e-mails e sequências de 8+ dígitos da base original
    alvos = {x for x in an.sensiveis if "@" in x or x.isdigit()}
    vazou = set()
    for v in out.values.ravel():
        low = str(v).lower()
        for tok in re.findall(r"[\w.\-]+@[\w.\-]+|\d{8,}", low):
            if tok in alvos:
                vazou.add(tok[:4] + "…")
    if vazou:
        sys.exit(f"ERRO: {len(vazou)} valores originais apareceram na saída. Nada foi gravado.")

    out.to_excel(a.saida, index=False)
    print(f"Amostra gravada: {a.saida} ({len(out)} linhas, {len(out.columns)} colunas)")
    print(f"Colunas descartadas por não terem regra: {len(descartadas)}")
    print("Verificação de vazamento: ok")


if __name__ == "__main__":
    main()
