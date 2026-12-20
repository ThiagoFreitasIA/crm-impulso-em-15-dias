#!/usr/bin/env python3
"""Gera uma exportação 100% fictícia, no mesmo formato da real, com sujeira de propósito
(duplicadas, CNPJ sem zero, telefone com +55, e-mail inválido, campos vazios).
Uso: python3 gerar_ficticios.py SAIDA.xlsx
"""
import random
import sys

import pandas as pd

random.seed(42)


def cnpj_valido(base12):
    def dv(base, pesos):
        s = sum(int(a) * b for a, b in zip(base, pesos)) % 11
        return "0" if s < 2 else str(11 - s)
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = dv(base12, p1)
    d2 = dv(base12 + d1, [6] + p1)
    return base12 + d1 + d2


EMPRESAS = []
for i in range(40):
    base = ("0" if i % 7 == 0 else str(random.randint(1, 9))) + "".join(str(random.randint(0, 9)) for _ in range(11))
    EMPRESAS.append({
        "nome": f"Empresa Fictícia {i:02d}",
        "cnpj": cnpj_valido(base),
        "tel": f"{random.choice(['41', '11', '31', '51'])}9{random.randint(10000000, 99999999)}",
        "email": f"contato{i}@empresaficticia{i}.com.br",
        "uf": random.choice(["PR", "SP", "MG", "RS", None]),
    })

ETAPAS = ["Novo Lead", "Conexão", "Oportunidade", "Proposta Enviada", "Negociação", "Aguardando Pagamento"]
ORIGENS = ["Site", "SITE", "site ", "Evento A", "Receptivo", None]
DONOS = [("Ana Teste", "ana@teste.com"), ("Bruno Teste", "bruno@teste.com"), (None, None)]

linhas = []
for n in range(200):
    e = random.choice(EMPRESAS)
    dono = random.choice(DONOS)
    cnpj = e["cnpj"]
    forma = n % 5
    if forma == 1:
        cnpj = f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"  # formatado
    elif forma == 2 and cnpj.startswith("0"):
        cnpj = cnpj[1:]  # zero perdido no Excel
    elif forma == 3:
        cnpj = None
    tel = e["tel"] if n % 3 else "+55 " + e["tel"]
    if n % 17 == 0:
        tel = "123"
    linhas.append({
        "Link": f"https://exemplo.invalid/deal/{100000 + n}", "Hash": f"h{n:05d}",
        "Funil": "Novo Funil de Vendas", "Etapa": random.choice(ETAPAS), "Status": "Aberta",
        "Titulo": e["nome"] if n % 4 else e["nome"].upper(),
        "Dono da oportunidade": dono[1], "Nome do dono da oportunidade": dono[0],
        "Origem": random.choice(ORIGENS), "Data de cadastro": pd.Timestamp("2026-10-01") + pd.Timedelta(days=n % 70),
        "Valor de P&S": random.choice([None, 0, round(random.uniform(1000, 90000), 2)]),
        "Tags": random.choice(["Escola Privada", "Escola Privada, Prioridade Alta", None]),
        "Nome fantasia (Empresa)": e["nome"] if n % 6 else e["nome"].lower() + " ",
        "CNPJ (Empresa)": cnpj, "Telefones (Empresa)": tel,
        "E-mail de contato (Empresa)": e["email"] if n % 11 else "email-sem-arroba",
        "Endereço - Estado (UF) (Empresa)": e["uf"],
        "Nome completo (Pessoa)": f"Pessoa Fictícia {n % 60}", "E-mail (Pessoa)": f"pessoa{n % 60}@gmail.com",
        "Observações": "texto livre com dado pessoal" if n % 2 else None,
        "Coluna nova sem regra": "deve ser descartada",
    })

pd.DataFrame(linhas).to_excel(sys.argv[1], index=False)
print(sys.argv[1], len(linhas), "linhas fictícias")
