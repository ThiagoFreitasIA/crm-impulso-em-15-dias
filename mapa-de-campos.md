# Mapa de campos: CRM atual → CRM novo

Dia 2 · 20/12. Documento interno: não aparece em vídeo, story ou print.

**Fonte:** as 99 colunas da exportação de oportunidades do CRM atual (o mesmo formato usado pelo dashboard), mais os números do dashboard de 18/12. Os números do dashboard são totais por etapa, vendedor e origem, e não linha a linha. Por isso, as contagens de duplicadas por CNPJ, telefone e nome saem no Dia 3, com a exportação.

## O que o dashboard de 18/12 já mostra de sujeira

| Problema | Onde | Quanto |
| --- | --- | --- |
| Empresa sem UF | Novo Funil, abertas | 111 de 228 (49%) |
| Sem UF em Proposta Enviada ou Negociação | Novo Funil | 13 |
| Sem valor em Proposta Enviada ou Negociação | Novo Funil | 7 |
| Origem escrita de formas diferentes | Novo Funil | 20 grafias |
| Sem dono / sem origem | Novo Funil | 2 / 2 |
| Sem nicho na tag | Novo Funil, abertas | 148 de 228 (65%) |
| Nicho e prioridade misturados na mesma tag | Tags | ex.: "Escola Privada + Prioridade Alta" |
| Oportunidade de marketing sem empresa ligada | Novo Funil | 20 |
| Motivos de perda repetidos | Todos os funis | 33 motivos; 4 variações de "sem retorno" |
| Sinais diretos de duplicada | Motivos de perda | "Oportunidade duplicada" e "Fechou por outro CNPJ" |

Volume da Carteira: 4.934 abertas (3.250 em Base/Carteira, 1.678 em Conexão, 6 em Oportunidade).

## Achado que muda o plano

O Novo Funil tem uma etapa **Novo Lead** antes de Conexão, e ela não estava no plano. Etapas reais: Novo Lead → Conexão → Oportunidade → Proposta Enviada → Negociação → Aguardando Pagamento → Ganho/Perdido. O funil de Representantes herda essa mesma sequência.

## Mapa

Ação: **manter** (vem como está) · **normalizar** (limpa na importação) · **separar** (vira mais de um campo) · **fora do MVP** (não importa agora).

### Oportunidade

| Coluna atual | Vai para | Ação |
| --- | --- | --- |
| Link, Hash | oportunidade.id_origem | manter (é a chave para não importar duas vezes) |
| Funil, Etapa | oportunidade.funil, oportunidade.etapa | normalizar pelos nomes cadastrados |
| Titulo | oportunidade.titulo | manter |
| Status, Situação | oportunidade.status | manter (as duas colunas dizem a mesma coisa) |
| Dono da oportunidade, Nome do dono | oportunidade.dono → usuário | normalizar pelo e-mail |
| Origem | oportunidade.origem | normalizar: 20 grafias → lista fechada |
| Data de cadastro, Data de fechamento, Previsão de fechamento | oportunidade.datas | manter |
| Lead-Timing, Lead-Timing da etapa | — | não importar: o CRM novo calcula |
| Valor de P&S | oportunidade.valor | manter (valor de produto, sem frete) |
| Valor de MRR, Valor da mensalidade | — | fora do MVP (78 abertas com zero) |
| Temperatura | oportunidade.temperatura | manter (Muito Quente, Quente, Morno, Frio) |
| Probabilidade de fechamento | oportunidade.probabilidade | manter |
| Tags | oportunidade.nicho, oportunidade.prioridade, tags | separar nicho e prioridade em campos próprios |
| (MP) Motivo de perda | oportunidade.motivo_perda | normalizar: 33 → lista por funil (Thiago define no Dia 4) |
| (MP) Comentário, Descrição, Observações, Notas | atividade (nota importada) | manter como nota |

### Empresa

| Coluna atual | Vai para | Ação |
| --- | --- | --- |
| CNPJ | empresa.cnpj | normalizar: só dígitos, recuperar zero perdido, validar |
| Razão social, Nome fantasia | empresa.razao_social, empresa.nome | manter |
| Cidade, UF | empresa.cidade, empresa.uf | normalizar; sem UF → deduzir pelo DDD do telefone |
| Segmento (Empresa), Segmento | empresa.segmento | normalizar (hoje são dois campos) |
| Telefones, E-mail de contato | empresa_contato_canal | normalizar: só dígitos; um telefone por linha |
| Website, Capital social | empresa.site, empresa.capital_social | manter |
| Regiões, Microregiões | — | não importar: a região vem da UF e do DDD |
| Cliente Isaac, Número de Alunos | empresa.campos_ganho | manter (obrigatórios no ganho) |

### Contato (pessoa)

| Coluna atual | Vai para | Ação |
| --- | --- | --- |
| Nome completo | contato.nome | manter |
| E-mail, Telefone, Telefone/celular | contato_canal | normalizar; um contato pode estar em mais de uma empresa |
| CPF | contato.cpf | manter só em pessoa física; sinaliza cliente sem CNPJ |
| Regiões, Microrregiões | — | não importar |

### Proposta, ganho e pedido

| Coluna atual | Vai para | Ação |
| --- | --- | --- |
| Item de interesse, Linha de interesse, Espaço do cliente, Medida do local | oportunidade.qualificacao | manter |
| Endereço de Entrega (Completo) | oportunidade.endereco_entrega | manter (obrigatório no ganho) |
| Código material, Descrição do material | proposta_item (provisório) | substituído pelo catálogo do ERP no Dia 12 |
| N° PEDIDO OMIE, Data do faturamento | oportunidade.pedido_erp | manter (ponte para a integração da fase 2) |

### Fora do MVP

| Grupo | Colunas |
| --- | --- |
| SAC e pós-venda | Causa do problema, Descrição da causa, Envolvidos, Solução, Modo de envio, Tipo de SAC, Reincidência, Cliente aprovou, Data do recebimento, Data de conclusão, Custo do transporte, Custo do produto, Comentário do cliente |
| Rastreamento de anúncios | utm_term a utm_fbclid, ad_*, Nome do anúncio, conjunto, campanha, Link do anúncio, url_conversao, primeira_mensagem, PRO |

Ficam só utm_source, utm_medium e utm_campaign, junto com a origem.

## O que a exportação de oportunidades não traz

Essas informações precisam vir da exportação completa:

- Atividades e histórico de etapas
- Contatos ligados a mais de uma empresa, que aparecem repetidos em oportunidades diferentes
- A lista de usuários e perfis

## Para decidir até o Dia 4 (22/12)

1. Manter a etapa Novo Lead no Novo Funil e no funil de Representantes? Recomendo que sim.
2. Separar nicho e prioridade em dois campos? Recomendo que sim: hoje estão misturados na mesma tag.
3. Qual é a lista final de motivos de perda por funil? Proposta: juntar as variações de "sem retorno" e transformar "Oportunidade duplicada" em fusão, em vez de perda.
