import io
import json
import os
import re
import unicodedata
import pandas as pd
import requests

URL_CSV_ML = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=1773072804&single=true&output=csv"
URL_CSV_AMAZON = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=134048884&single=true&output=csv"
URL_CSV_AVALIACOES_AMZ = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=329618718&single=true&output=csv"
URL_CSV_VIA = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=876023604&single=true&output=csv"
URL_CSV_NOTAS_PAGE = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=1342007728&single=true&output=csv"
URL_CSV_OCTADESK = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRkQ9fL3ZJl5crZCKc_yrwkm4enTZbZD-eydm6s-NFgvzFDm0qEVAHsELLiQUwku12F39QBo-b7FCx0/pub?gid=0&single=true&output=csv"
URL_CSV_TRATATIVAS_CLIENTES = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=1225893524&single=true&output=csv"
URL_CSV_NOTION_TRATS = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRWr2yKLLA3zpokmqfZAeHeqUCgK_rtKYX7Fceb0FBI0YqNqYWHOcVklVccOiVvQAYU39T6glLbgK7D/pub?gid=1225893524&single=true&output=csv"

OUTPUT_JSON = "impactos_ml.json"

MARCAS_CADASTRADAS = [
    "Imbera",
    "Ssound",
    "Philco",
    "Dako",
    "Multilaser",
    "Electrolux",
    "Pulse",
    "Midea",
    "Mueller",
    "Esmaltec",
    "Itatiaia",
    "Wanke",
    "Braslar",
    "Atlas",
    "Wanker",
]


def remover_acentos(texto):
  if pd.isna(texto) or not texto:
    return ""
  return (
      "".join(
          c
          for c in unicodedata.normalize("NFD", str(texto))
          if unicodedata.category(c) != "Mn"
      )
      .upper()
      .strip()
  )


def limpar_identificador(val):
  if pd.isna(val) or val is None:
    return ""
  s = str(val).strip()
  if s.upper() in ["NAN", "NONE", "NAT", "-"]:
    return ""
  if s.endswith(".0"):
    s = s[:-2]
  return s


def limpar_texto(val):
  if pd.isna(val) or val is None:
    return ""
  s = str(val).strip()
  if s.upper() in ["NAN", "NONE", "NAT", "-"]:
    return ""
  return s


def normalizar_data_br(val):
  s = limpar_texto(val)
  if not s:
    return ""
  parte_data = s.split(" ")[0].strip()
  m_iso = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", parte_data)
  if m_iso:
    return f"{int(m_iso.group(3)):02d}/{int(m_iso.group(2)):02d}/{m_iso.group(1)}"
  m_br = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$", parte_data)
  if m_br:
    ano = m_br.group(3)
    if len(ano) == 2:
      ano = "20" + ano
    return f"{int(m_br.group(1)):02d}/{int(m_br.group(2)):02d}/{ano}"
  return parte_data


def extrair_numero(val):
  if pd.isna(val) or val is None:
    return None
  s = str(val).strip()
  if not s or s.upper() in ["NAN", "NONE", "NAT", "-"]:
    return None
  s_clean = s.replace("%", "").replace(" ", "").replace(",", ".")
  match = re.search(r"-?\d+(\.\d+)?", s_clean)
  if match:
    try:
      return float(match.group(0))
    except ValueError:
      return None
  return None


def extrair_marca(produto, marca_planilha=""):
  marcas_norm = sorted(
      set(remover_acentos(m) for m in MARCAS_CADASTRADAS if m.strip()),
      key=len,
      reverse=True,
  )

  m_plan = remover_acentos(marca_planilha)
  if m_plan in marcas_norm:
    return m_plan

  if produto:
    prod_up = remover_acentos(produto)
    for m in marcas_norm:
      if re.search(r"(?<![A-Z0-9])" + re.escape(m) + r"(?![A-Z0-9])", prod_up):
        return m

  return "OUTROS"


def extrair_nome_assunto(assunto):
  s = limpar_texto(assunto)
  if not s:
    return ""
  partes = [p.strip() for p in re.split(r"\s*[\-|]\s*", s) if p.strip()]
  if len(partes) > 1:
    return partes[-1]
  return s


def parse_csv_dinamico(url, palavras_chave_cabecalho, default_header_idx=1):
  resp = requests.get(url, timeout=30)
  resp.encoding = "utf-8"
  linhas = resp.text.splitlines()

  header_idx = default_header_idx
  for i, linha in enumerate(linhas[:25]):
    linha_norm = remover_acentos(linha)
    matches = sum(1 for kw in palavras_chave_cabecalho if kw in linha_norm)
    if matches >= 2:
      header_idx = i
      break

  csv_ajustado = "\n".join(linhas[header_idx:])
  df = pd.read_csv(io.StringIO(csv_ajustado), dtype=str)
  df.columns = [str(c).strip() for c in df.columns]
  df = df.dropna(how="all")
  return df


def encontrar_coluna_exata(df, candidatos, excluir_substrings=None):
  if excluir_substrings is None:
    excluir_substrings = []
  excluir_norm = [remover_acentos(e) for e in excluir_substrings]

  cols_norm = {}
  for c in df.columns:
    c_norm = remover_acentos(c)
    if any(ex in c_norm for ex in excluir_norm):
      continue
    cols_norm[c_norm] = c

  for cand in candidatos:
    cand_norm = remover_acentos(cand)
    if cand_norm in cols_norm:
      return cols_norm[cand_norm]

  for cand in candidatos:
    cand_norm = remover_acentos(cand)
    for k, orig in cols_norm.items():
      if cand_norm in k:
        return orig

  return None


def mapear_marketplace_octadesk(valor_loja):
  norm = remover_acentos(valor_loja)
  if not norm:
    return "OUTROS"
  if "MERCADO LIVRE" in norm or "MERCADOLIVRE" in norm or norm == "ML":
    return "MERCADO LIVRE"
  if "AMAZON" in norm or norm == "AMZ":
    return "AMAZON"
  if "SHOPEE" in norm or "SHOPPE" in norm:
    return "SHOPEE"
  if (
      "CASAS BAHIA" in norm
      or "PONTO FRIO" in norm
      or "PONTO" in norm
      or "VIA VAREJO" in norm
      or "VAREJO" in norm
      or norm == "VIA"
      or "VIA" in norm
  ):
    return "VIA"
  if "MAGAZINE LUIZA" in norm or "MAGALU" in norm:
    return "MAGAZINE LUIZA"
  return "OUTROS"


def processar_octadesk():
  try:
    df = parse_csv_dinamico(
        URL_CSV_OCTADESK,
        [
            "GRUPO",
            "ASSUNTO",
            "LOJA__MARKETPLACE",
            "DATA CRIACAO",
            "ULTIMA ATUALIZACAO",
            "TRANSPORTADORA",
        ],
        default_header_idx=0,
    )
    print("COLUNAS OCTADESK:", list(df.columns))

    col_numero = encontrar_coluna_exata(
        df,
        ["NUMERO", "NÚMERO"],
        excluir_substrings=["PEDIDO", "VENDA", "RASTREIO", "TELEFONE"],
    )
    col_grupo = encontrar_coluna_exata(df, ["GRUPO"])
    col_loja = encontrar_coluna_exata(
        df, ["LOJA__MARKETPLACE", "LOJA MARKETPLACE", "MARKETPLACE", "LOJA"]
    )
    col_assunto = encontrar_coluna_exata(df, ["ASSUNTO"])
    col_pedido = encontrar_coluna_exata(
        df,
        [
            "numero_do_pedido",
            "NUMERO_DO_PEDIDO",
            "NUMERO DO PEDIDO",
            "PEDIDO",
            "ID_PEDIDO",
        ],
    )
    col_data_criacao = encontrar_coluna_exata(
        df, ["DATA CRIACAO", "DATA DE CRIACAO"]
    )
    col_ultima_atualizacao = encontrar_coluna_exata(
        df, ["ULTIMA ATUALIZACAO"]
    )
    col_data_solicitacao = encontrar_coluna_exata(
        df,
        [
            "data_entrada_solicita_o_devolu_o",
            "DATA_ENTRADA_SOLICITA_O_DEVOLU_O",
            "DATA ENTRADA SOLICITACAO DEVOLUCAO",
            "DATA_ENTRADA_SOLICITACAO_DEVOLUCAO",
        ],
    )
    col_transportadora = encontrar_coluna_exata(
        df, ["TRANSPORTADORA", "transportadora"]
    )
    col_rastreio = encontrar_coluna_exata(
        df,
        [
            "rastreamento_nf_dev_ou_correios",
            "RASTREAMENTO_NF_DEV_OU_CORREIOS",
            "RASTREAMENTO NF DEV OU CORREIOS",
            "RASTREAMENTO",
        ],
    )

    registros_devolucao = []
    registros_sac = []
    registros_envio = []
    registros_todos_tickets = []

    for _, row in df.iterrows():
      grupo_val = limpar_texto(row[col_grupo]) if col_grupo else ""
      grupo_norm = remover_acentos(grupo_val)

      is_devolucao = "SOLICITACAO DE DEVOLUCAO" in grupo_norm
      is_sac = "ATENDIMENTO SAC" in grupo_norm
      is_envio = "ENVIO DE PRODUTO" in grupo_norm

      loja_raw = limpar_texto(row[col_loja]) if col_loja else ""
      mp_padrao = mapear_marketplace_octadesk(loja_raw)
      assunto_raw = limpar_texto(row[col_assunto]) if col_assunto else ""
      titulo_nome = extrair_nome_assunto(assunto_raw)
      numero_val = limpar_identificador(row[col_numero]) if col_numero else ""
      pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""

      if numero_val and pedido_val:
        registros_todos_tickets.append({
            "numero": numero_val,
            "pedido": pedido_val,
            "grupo": grupo_val,
            "assunto_completo": assunto_raw,
            "titulo": titulo_nome,
            "data_criacao": (
                limpar_texto(row[col_data_criacao]) if col_data_criacao else ""
            ),
        })

      if not is_devolucao and not is_sac and not is_envio:
        continue

      item = {
          "numero": numero_val,
          "pedido": pedido_val,
          "grupo": grupo_val,
          "loja_raw": loja_raw,
          "marketplace": mp_padrao,
          "assunto_completo": assunto_raw,
          "titulo": titulo_nome,
          "data_criacao": (
              limpar_texto(row[col_data_criacao]) if col_data_criacao else ""
          ),
          "ultima_atualizacao": (
              limpar_texto(row[col_ultima_atualizacao])
              if col_ultima_atualizacao
              else ""
          ),
          "data_solicitacao": (
              limpar_texto(row[col_data_solicitacao])
              if col_data_solicitacao
              else ""
          ),
          "transportadora": (
              limpar_texto(row[col_transportadora]) if col_transportadora else ""
          ),
          "rastreio": limpar_texto(row[col_rastreio]) if col_rastreio else "",
      }

      if is_devolucao:
        registros_devolucao.append(item)
      if is_sac:
        registros_sac.append(item)
      if is_envio:
        registros_envio.append(item)

    return registros_devolucao, registros_sac, registros_envio, registros_todos_tickets
  except Exception as e:
    print(f"Aviso ao ler planilha OctaDesk: {e}")
    return [], [], [], []


def carregar_historico_notas_page(caminho_json=OUTPUT_JSON):
  if not os.path.exists(caminho_json):
    return []
  try:
    with open(caminho_json, "r", encoding="utf-8") as f:
      dados_antigos = json.load(f)
    historico = dados_antigos.get("notas_page", [])
    historico_valido = [
        item
        for item in historico
        if item.get("data")
        and "%" not in str(item.get("data"))
        and re.search(r"\d{2}/\d{2}/\d{4}", str(item.get("data")))
    ]
    return historico_valido
  except Exception as e:
    print("Aviso ao ler histórico anterior:", e)
    return []


def processar_notas_page():
  historico = carregar_historico_notas_page(OUTPUT_JSON)

  try:
    resp = requests.get(URL_CSV_NOTAS_PAGE, timeout=30)
    resp.encoding = "utf-8"
    df = pd.read_csv(io.StringIO(resp.text), header=0, dtype=str)
    df.columns = [str(c).strip() for c in df.columns]
    print("COLUNAS NOTAS_PAGE:", list(df.columns))

    col_data = encontrar_coluna_exata(
        df,
        [
            "DATA_ATUALIZACAO",
            "DATA ATUALIZACAO",
            "DATA_ATUALIZAÇÃO",
            "DATA ATUALIZAÇÃO",
            "DATA DA ATUALIZACAO",
            "DATA",
            "ATUALIZACAO",
        ],
    )

    mapeamento_metricas = {
        "reclamacoes_ml": ["Reclamações ML", "Reclamacoes ML"],
        "mediacoes_ml": ["Mediações ML", "Mediacoes ML"],
        "vendas_canceladas_ml": ["Vendas Canceladas ML"],
        "envios_incorretos_ml": ["Envios Incorretos ML"],
        "pedidos_problema_amz": ["Pedidos com Problema Amazon"],
        "problemas_envios_amz": ["Problemas Envios Amazon"],
        "agilidade_magalu": ["Agilidade de Atendimento MagaLu"],
        "cancelamentos_magalu": ["Cancelamentos MagaLu"],
        "avaliacao_magalu": [
            "Avaliação da Loja MagaLu",
            "Avaliacao da Loja MagaLu",
        ],
        "reclamacoes_via": ["Reclamações VIA", "Reclamacoes VIA"],
        "cancelamentos_via": ["Cancelamentos VIA"],
        "nao_cumprimento_shopee": [
            "Taxa de Não Cumprimento Shoppe",
            "Taxa de Nao Cumprimento Shoppe",
            "Taxa de Não Cumprimento Shopee",
        ],
        "taxa_resposta_shopee": ["Taxa de Resposta Shopee"],
        "nota_shopee": ["Nota da Loja Shopee"],
    }

    colunas_encontradas = {}
    for chave, cands in mapeamento_metricas.items():
      colunas_encontradas[chave] = encontrar_coluna_exata(df, cands)

    novos_registros = []
    for _, row in df.iterrows():
      data_str = normalizar_data_br(row[col_data]) if col_data else ""
      item = {"data": data_str, "valores": {}, "raw": {}}
      tem_alguma_metrica = False

      for chave, col_nome in colunas_encontradas.items():
        raw_val = limpar_texto(row[col_nome]) if col_nome else ""
        num_val = extrair_numero(raw_val)
        item["raw"][chave] = raw_val
        item["valores"][chave] = num_val
        if raw_val != "" or num_val is not None:
          tem_alguma_metrica = True

      if tem_alguma_metrica:
        novos_registros.append(item)

    for novo in novos_registros:
      data_nova = novo.get("data", "").strip()
      if data_nova:
        idx_existente = next(
            (i for i, h in enumerate(historico) if h.get("data") == data_nova),
            None,
        )
        if idx_existente is not None:
          historico[idx_existente] = novo
        else:
          historico.append(novo)
      else:
        if not historico or historico[-1].get("valores") != novo.get("valores"):
          historico.append(novo)

    def chave_ordenacao_data(reg):
      d = reg.get("data", "")
      m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", d)
      if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
      return "0000-00-00"

    historico.sort(key=chave_ordenacao_data)
    return historico
  except Exception as e:
    print(f"Aviso ao ler Notas_Page: {e}")
    return historico


def processar_ml():
  df = parse_csv_dinamico(
      URL_CSV_ML,
      ["TEMPO DE IMPACTO", "MOTIVO DA RECLAMACAO", "ACAO TOMADA", "PRODUTO"],
      default_header_idx=1,
  )
  print("COLUNAS ML:", list(df.columns))

  col_pedido = encontrar_coluna_exata(
      df, ["PEDIDO", "ID PEDIDO", "NUM PEDIDO", "ID DO PEDIDO"]
  )
  col_n_venda = encontrar_coluna_exata(
      df,
      [
          "N° VENDA",
          "Nº VENDA",
          "NO VENDA",
          "N VENDA",
          "N° DA VENDA",
          "Nº DA VENDA",
          "VENDA",
      ],
  )
  col_data_pedido = encontrar_coluna_exata(
      df,
      [
          "DATA DA RECLAMACAO",
          "DATA DA RECLAMAÇÃO",
          "DATA",
          "DATA DA VENDA",
          "DATA DO PEDIDO",
      ],
  )
  col_status_valido = encontrar_coluna_exata(
      df, ["TEMPO DE IMPACTO", "TEMPO IMPACTO", "VALIDACAO"]
  )
  col_produto = encontrar_coluna_exata(df, ["PRODUTO", "PRODUTO DA RECLAMACAO"])
  col_marca = encontrar_coluna_exata(df, ["MARCA", "FABRICANTE"])
  col_motivo = encontrar_coluna_exata(
      df, ["MOTIVO DA RECLAMACAO", "MOTIVO DA RECLAMAÇÃO", "MOTIVO"]
  )
  col_status_g = encontrar_coluna_exata(
      df, ["ACAO TOMADA", "AÇÃO TOMADA", "STATUS", "SITUACAO"]
  )
  col_sku = encontrar_coluna_exata(
      df, ["SKU", "CODIGO SKU", "ID DE RECLAMACAO"]
  )
  col_transportadora = encontrar_coluna_exata(
      df, ["TRANSPORTADORA", "TRANSP", "LOGISTICA"]
  )
  col_comentario = encontrar_coluna_exata(
      df, ["COMENTARIO", "COMENTÁRIO", "OBSERVACAO", "OBSERVAÇÃO", "OBS"]
  )

  registros = []
  for _, row in df.iterrows():
    valido_val = (
        str(row[col_status_valido]).strip()
        if col_status_valido and pd.notna(row[col_status_valido])
        else ""
    )
    status_g_val = (
        str(row[col_status_g]).strip()
        if col_status_g and pd.notna(row[col_status_g])
        else ""
    )

    valido_clean = remover_acentos(valido_val)
    status_g_clean = remover_acentos(status_g_val)

    is_valido = ("VALIDO" in valido_clean) and ("INVALIDO" not in valido_clean)
    status_afetam = ["EM MEDIACAO", "REVISAO RECUSADA", "NAO SOLICITADA"]
    is_afetando = is_valido and (status_g_clean in status_afetam)

    pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
    n_venda_val = limpar_identificador(row[col_n_venda]) if col_n_venda else ""
    prod_nome = (
        str(row[col_produto]).strip()
        if col_produto and pd.notna(row[col_produto])
        else ""
    )
    marca_col_val = limpar_texto(row[col_marca]) if col_marca else ""
    coment = limpar_texto(row[col_comentario]) if col_comentario else ""
    data_ped = (
        str(row[col_data_pedido]).strip()
        if col_data_pedido and pd.notna(row[col_data_pedido])
        else ""
    )

    if not pedido_val and not n_venda_val and not prod_nome:
      continue

    registros.append({
        "pedido": pedido_val,
        "n_venda": n_venda_val,
        "sku": (
            str(row[col_sku]).strip()
            if col_sku and pd.notna(row[col_sku])
            else "N/A"
        ),
        "produto": prod_nome,
        "marca": extrair_marca(prod_nome, marca_col_val),
        "motivo": (
            str(row[col_motivo]).strip()
            if col_motivo and pd.notna(row[col_motivo])
            else ""
        ),
        "transportadora": (
            str(row[col_transportadora]).strip()
            if col_transportadora and pd.notna(row[col_transportadora])
            else ""
        ),
        "status": status_g_val,
        "tempo_impacto": valido_val,
        "data_pedido": data_ped,
        "comentario": coment,
        "is_valido": is_valido,
        "is_afetando": is_afetando,
    })
  return registros


def processar_amazon():
  df = parse_csv_dinamico(
      URL_CSV_AMAZON,
      ["PEDIDO", "IMPACTO", "MOTIVO", "PRODUTO"],
      default_header_idx=1,
  )
  print("COLUNAS AMAZON:", list(df.columns))

  col_pedido = encontrar_coluna_exata(
      df, ["ID DO PEDIDO", "PEDIDO", "NUMERO DO PEDIDO"]
  )
  col_data_sol = encontrar_coluna_exata(
      df, ["DATA SOLICITACAO", "DATA DA SOLICITACAO", "DATA PEDIDO", "DATA"]
  )
  col_data_rei = encontrar_coluna_exata(
      df, ["DATA REIVINDICACAO", "DATA DA REIVINDICACAO", "REIVINDICACAO"]
  )
  col_sku = encontrar_coluna_exata(df, ["SKU", "ASIN"])
  col_produto = encontrar_coluna_exata(df, ["PRODUTO", "TITULO", "ITEM"])
  col_marca = encontrar_coluna_exata(df, ["MARCA", "FABRICANTE"])
  col_motivo = encontrar_coluna_exata(
      df, ["MOTIVO", "MOTIVO DA RECLAMACAO", "MOTIVO DA REIVINDICACAO"]
  )
  col_transp = encontrar_coluna_exata(df, ["TRANSPORTADORA", "ENVIO"])
  col_impacto = encontrar_coluna_exata(df, ["IMPACTO", "STATUS", "SITUACAO"])
  col_valor = encontrar_coluna_exata(df, ["RESULTADO", "VALOR"])
  col_reembolso = encontrar_coluna_exata(
      df, ["REEMBOLSO", "VALOR REEMBOLSO", "VALOR DO REEMBOLSO"]
  )
  col_comentario = encontrar_coluna_exata(
      df, ["COMENTARIO", "COMENTARIOS", "OBSERVACAO", "OBS"]
  )

  registros = []
  for _, row in df.iterrows():
    pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
    if not pedido_val:
      continue

    impacto_val = (
        str(row[col_impacto]).strip()
        if col_impacto and pd.notna(row[col_impacto])
        else ""
    )
    impacto_clean = remover_acentos(impacto_val)

    is_removido = "REMOVIDO" in impacto_clean or "NEGADA" in impacto_clean
    is_valido = impacto_clean != "" and "DESCONSIDERAR" not in impacto_clean
    is_afetando = is_valido and not is_removido

    prod_nome = (
        str(row[col_produto]).strip()
        if col_produto and pd.notna(row[col_produto])
        else ""
    )
    marca_col_val = limpar_texto(row[col_marca]) if col_marca else ""

    registros.append({
        "pedido": pedido_val,
        "data_solicitacao": (
            str(row[col_data_sol]).strip()
            if col_data_sol and pd.notna(row[col_data_sol])
            else ""
        ),
        "data_reivindicacao": (
            str(row[col_data_rei]).strip()
            if col_data_rei and pd.notna(row[col_data_rei])
            else ""
        ),
        "sku": (
            str(row[col_sku]).strip()
            if col_sku and pd.notna(row[col_sku])
            else "N/A"
        ),
        "marca": extrair_marca(prod_nome, marca_col_val),
        "produto": prod_nome,
        "motivo": (
            str(row[col_motivo]).strip()
            if col_motivo and pd.notna(row[col_motivo])
            else ""
        ),
        "transportadora": (
            str(row[col_transp]).strip()
            if col_transp and pd.notna(row[col_transp])
            else ""
        ),
        "impacto": impacto_val,
        "valor": (
            str(row[col_valor]).strip()
            if col_valor and pd.notna(row[col_valor])
            else ""
        ),
        "reembolso": (
            str(row[col_reembolso]).strip()
            if col_reembolso and pd.notna(row[col_reembolso])
            else ""
        ),
        "comentario": (
            limpar_texto(row[col_comentario]) if col_comentario else ""
        ),
        "is_valido": is_valido,
        "is_afetando": is_afetando,
    })
  return registros


def processar_avaliacoes_amazon():
  df = parse_csv_dinamico(
      URL_CSV_AVALIACOES_AMZ,
      ["PEDIDO", "SITUACAO", "TEMPO DE IMPACTO", "ESTRELAS", "COMENTARIOS"],
      default_header_idx=1,
  )
  print("COLUNAS AVALIACOES AMAZON:", list(df.columns))

  col_pedido = encontrar_coluna_exata(
      df, ["ID DO PEDIDO", "PEDIDO", "NUMERO DO PEDIDO"]
  )
  col_data = encontrar_coluna_exata(
      df,
      ["DATA", "DATA DA AVALIACAO", "DATA AVALIACAO"],
      excluir_substrings=["ACAO"],
  )
  col_data_acao = encontrar_coluna_exata(
      df,
      [
          "DATA DA ACAO",
          "DATA ACAO",
          "DATA DO CHAMADO",
          "DATA CHAMADO",
          "DATA DA AÇÃO",
      ],
  )
  col_tempo_impacto = encontrar_coluna_exata(
      df, ["TEMPO DE IMPACTO", "TEMPO IMPACTO", "VALIDACAO"]
  )
  col_situacao = encontrar_coluna_exata(df, ["SITUACAO", "SITUAÇÃO", "STATUS"])
  col_estrelas = encontrar_coluna_exata(
      df, ["ESTRELAS", "NOTA", "AVALIACAO", "NOTA DA AVALIACAO"]
  )
  col_comentarios = encontrar_coluna_exata(
      df, ["COMENTARIOS", "COMENTARIO", "COMENTÁRIOS", "COMENTÁRIO"]
  )
  col_resposta = encontrar_coluna_exata(
      df, ["RESPOSTA DA AVALIACAO", "RESPOSTA AVALIACAO", "RESPOSTA"]
  )
  col_sku = encontrar_coluna_exata(df, ["SKU", "ASIN", "CODIGO"])
  col_produto = encontrar_coluna_exata(
      df, ["PRODUTO", "TITULO", "NOME DO PRODUTO", "ITEM"]
  )
  col_marca = encontrar_coluna_exata(df, ["MARCA", "FABRICANTE"])
  col_transp = encontrar_coluna_exata(
      df, ["TRANSPORTADORA", "TRANSP", "ENVIO", "LOGISTICA"]
  )
  col_num_chamado = encontrar_coluna_exata(
      df,
      [
          "NUMERO CHAMADO",
          "NUMERO DO CHAMADO",
          "N CHAMADO",
          "N° CHAMADO",
          "Nº CHAMADO",
          "CHAMADO",
      ],
  )

  registros = []
  for _, row in df.iterrows():
    pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
    coment_val = limpar_texto(row[col_comentarios]) if col_comentarios else ""
    prod_nome = limpar_texto(row[col_produto]) if col_produto else ""
    marca_col_val = limpar_texto(row[col_marca]) if col_marca else ""

    if not pedido_val and not coment_val and not prod_nome:
      continue

    tempo_val = (
        limpar_texto(row[col_tempo_impacto]) if col_tempo_impacto else ""
    )
    situacao_val = limpar_texto(row[col_situacao]) if col_situacao else ""

    tempo_clean = remover_acentos(tempo_val)
    situacao_clean = remover_acentos(situacao_val)

    is_valido = ("VALIDO" in tempo_clean) and ("INVALIDO" not in tempo_clean)
    situacoes_afetam = ["RESPONDIDA", "CHAMADO ABERTO", "EM CHAMADO PREMIUM"]
    is_afetando = is_valido and (situacao_clean in situacoes_afetam)

    registros.append({
        "pedido": pedido_val,
        "data": limpar_texto(row[col_data]) if col_data else "",
        "data_acao": limpar_texto(row[col_data_acao]) if col_data_acao else "",
        "tempo_impacto": tempo_val,
        "situacao": situacao_val,
        "estrelas": limpar_texto(row[col_estrelas]) if col_estrelas else "",
        "comentario": coment_val,
        "resposta": limpar_texto(row[col_resposta]) if col_resposta else "",
        "sku": limpar_texto(row[col_sku]) if col_sku else "N/A",
        "marca": extrair_marca(prod_nome, marca_col_val),
        "produto": prod_nome,
        "transportadora": limpar_texto(row[col_transp]) if col_transp else "",
        "numero_chamado": (
            limpar_identificador(row[col_num_chamado]) if col_num_chamado else ""
        ),
        "is_valido": is_valido,
        "is_afetando": is_afetando,
    })

  return registros


def processar_via():
  df = parse_csv_dinamico(
      URL_CSV_VIA,
      [
          "PEDIDO",
          "PROTOCOLO",
          "TEMPO IMPACTO",
          "MOTIVO RELATADO",
          "TRANSPORTADORA",
      ],
      default_header_idx=1,
  )
  print("COLUNAS VIA:", list(df.columns))

  col_pedido = encontrar_coluna_exata(
      df, ["PEDIDO", "NUMERO DO PEDIDO", "ID DO PEDIDO"]
  )
  col_protocolo = encontrar_coluna_exata(
      df,
      ["PROTOCOLO", "NUMERO PROTOCOLO", "N PROTOCOLO"],
      excluir_substrings=["DATA"],
  )
  col_data = encontrar_coluna_exata(
      df, ["DATA DO PROTOCOLO", "DATA PROTOCOLO", "DATA"]
  )
  col_tempo_impacto = encontrar_coluna_exata(
      df, ["TEMPO IMPACTO", "TEMPO DE IMPACTO", "VALIDACAO"]
  )
  col_status_impacto = encontrar_coluna_exata(
      df,
      ["STATUS IMPACTO", "STATUS DO IMPACTO", "ANALISE", "ANÁLISE", "STATUS"],
  )
  col_motivo = encontrar_coluna_exata(
      df, ["MOTIVO RELATADO", "MOTIVO DA RECLAMACAO", "MOTIVO"]
  )
  col_transp = encontrar_coluna_exata(
      df, ["TRANSPORTADORA", "TRANSP", "LOGISTICA", "ENVIO"]
  )
  col_sku = encontrar_coluna_exata(df, ["SKU", "CODIGO SKU", "CODIGO"])
  col_produto = encontrar_coluna_exata(
      df, ["PRODUTO", "NOME DO PRODUTO", "TITULO", "ITEM"]
  )
  col_marca = encontrar_coluna_exata(df, ["MARCA", "FABRICANTE"])
  col_comentario = encontrar_coluna_exata(
      df, ["COMENTARIO", "COMENTÁRIO", "COMENTARIOS", "OBSERVACAO", "OBS"]
  )

  registros = []
  for _, row in df.iterrows():
    pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
    protocolo_val = (
        limpar_identificador(row[col_protocolo]) if col_protocolo else ""
    )
    prod_nome = limpar_texto(row[col_produto]) if col_produto else ""
    marca_col_val = limpar_texto(row[col_marca]) if col_marca else ""
    coment_val = limpar_texto(row[col_comentario]) if col_comentario else ""

    if (
        not pedido_val
        and not protocolo_val
        and not prod_nome
        and not coment_val
    ):
      continue

    tempo_val = (
        limpar_texto(row[col_tempo_impacto]) if col_tempo_impacto else ""
    )
    status_val = (
        limpar_texto(row[col_status_impacto]) if col_status_impacto else ""
    )

    tempo_clean = remover_acentos(tempo_val)
    status_clean = remover_acentos(status_val)

    is_valido = ("VALIDO" in tempo_clean) and ("INVALIDO" not in tempo_clean)
    status_afetam = [
        "MANTIDO",
        "ABERTO",
        "SEGUNDA ANALISE",
        "CRIAR",
        "NAO SE APLICA",
    ]
    is_afetando = is_valido and (status_clean in status_afetam)

    registros.append({
        "pedido": pedido_val,
        "protocolo": protocolo_val,
        "data": limpar_texto(row[col_data]) if col_data else "",
        "tempo_impacto": tempo_val,
        "status_impacto": status_val,
        "motivo": limpar_texto(row[col_motivo]) if col_motivo else "",
        "transportadora": limpar_texto(row[col_transp]) if col_transp else "",
        "sku": limpar_texto(row[col_sku]) if col_sku else "N/A",
        "marca": extrair_marca(prod_nome, marca_col_val),
        "produto": prod_nome,
        "comentario": coment_val,
        "is_valido": is_valido,
        "is_afetando": is_afetando,
    })

  return registros


def mapear_marketplace_tratativas(valor_mp):
  norm = remover_acentos(valor_mp)
  if not norm:
    return "OUTROS"
  if "MERCADO LIVRE" in norm or "MERCADOLIVRE" in norm or norm == "ML":
    return "MERCADO LIVRE"
  if "AMAZON" in norm or norm == "AMZ":
    return "AMAZON"
  if "SHOPEE" in norm or "SHOPPE" in norm:
    return "SHOPEE"
  if (
      "CASAS BAHIA" in norm
      or "PONTO FRIO" in norm
      or "PONTO" in norm
      or "VIA VAREJO" in norm
      or "VAREJO" in norm
      or norm == "VIA"
      or "VIA" in norm
  ):
    return "VIA"
  if "MAGAZINE LUIZA" in norm or "MAGALU" in norm:
    return "MAGAZINE LUIZA"
  return "OUTROS"


def classificar_descricao_falha_entrega(descricao):
  norm = remover_acentos(descricao)
  if not norm:
    return "Outros"

  # 1. Recusa do Cliente
  termos_recusa = [
      "RECUSA",
      "RECUSOU",
      "RECUSADO",
      "NAO QUIS RECEBER",
      "DESISTIU DA COMPRA",
      "DEVOLUCAO SOLICITADA PELO CLIENTE",
      "CLIENTE REJEITOU",
      "REJEITADO PELO DESTINATARIO",
  ]
  if any(t in norm for t in termos_recusa):
    return "Recusa do Cliente"

  # 2. Cliente Ausente
  termos_ausente = [
      "AUSENTE",
      "DESTINATARIO AUSENTE",
      "CLIENTE AUSENTE",
      "NAO HAVIA NINGUEM",
      "NINGUEM PARA RECEBER",
      "FECHADO",
      "ESTABELECIMENTO FECHADO",
      "LOCAL FECHADO",
      "CARTEIRO NAO ATENDIDO",
      "NAO ATENDIDO",
      "TENTATIVA DE ENTREGA",
  ]
  if any(t in norm for t in termos_ausente):
    return "Cliente Ausente"

  # 3. Contato ou Endereço
  termos_endereco_contato = [
      "ENDERECO",
      "LOGRADOURO",
      "NUMERO INEXISTENTE",
      "NUMERACAO IRREGULAR",
      "INSUFICIENTE",
      "INCOMPLETO",
      "INCORRETO",
      "NAO LOCALIZADO",
      "NAO ENCONTRADO",
      "DESCONHECIDO NO LOCAL",
      "MUDOU-SE",
      "MUDOU SE",
      "CEP",
      "COMPLEMENTO",
      "PONTO DE REFERENCIA",
      "DADOS DE CONTATO",
      "TELEFONE",
      "CONTATO",
      "AREA DE RISCO",
      "ZONA RURAL",
      "DIFICIL ACESSO",
  ]
  if any(t in norm for t in termos_endereco_contato):
    return "Contato ou Endereço"

  # 4. Outros (ex.: chuva, bloqueio policial, avaria, extravio, etc.)
  return "Outros"


def mapear_acao_tratativas(valor_acao):
  norm = remover_acentos(valor_acao)
  if not norm:
    return ""
  if norm == "SAC" or "CONTATO FEITO PELO SAC" in norm or "CONTATO SAC" in norm:
    return "SAC"
  if norm in ["ATENDIDO", "ATENDIDA", "ATENDIDOS", "ATENDIDAS"] or "FINALIZADO" in norm:
    return "ATENDIDO"
  if "PRIMEIRO CONTATO" in norm:
    return "PRIMEIRO CONTATO"
  if (
      "DADOS ENVIADOS PARA A TRANSPORTADORA" in norm
      or "DADOS ENVIADOS PARA TRANSPORTADORA" in norm
      or "ENVIADO TRANSPORTADORA" in norm
  ):
    return "DADOS ENVIADOS PARA A TRANSPORTADORA"
  return limpar_texto(valor_acao)


def mapear_acao_atraso(valor_acao):
  norm = remover_acentos(valor_acao)
  if not norm:
    return ""
  if "ATRASO COBRADO" in norm or "COBRADO" in norm:
    return "ATRASO COBRADO"
  if "NOVA PREVISAO" in norm:
    return "NOVA PREVISAO"
  return norm


def processar_tratativas_clientes():
  """
  Lê a aba Notion_Trats e retorna apenas pedidos com Status == 'PROBLEMA'
  (se mudar para Entregue, deixa de aparecer nas Falhas de Entregas).
  """
  try:
    df = parse_csv_dinamico(
        URL_CSV_TRATATIVAS_CLIENTES,
        ["PEDIDO", "COMPRADOR", "TRANSPORTADORA", "ACAO", "MARKETPLACE"],
        default_header_idx=0,
    )
    print("COLUNAS TRATATIVAS CLIENTES:", list(df.columns))

    col_pedido = encontrar_coluna_exata(
        df,
        [
            "N° PEDIDO",
            "Nº PEDIDO",
            "NO PEDIDO",
            "N PEDIDO",
            "NUMERO DO PEDIDO",
            "ID DO PEDIDO",
            "PEDIDO",
        ],
    )
    col_comprador = encontrar_coluna_exata(
        df, ["COMPRADOR", "CLIENTE", "NOME DO COMPRADOR", "NOME DO CLIENTE"]
    )
    col_comprador = encontrar_coluna_exata(
        df, ["COMPRADOR", "CLIENTE", "NOME DO COMPRADOR", "NOME DO CLIENTE"]
    )
    col_transportadora = encontrar_coluna_exata(
        df, ["TRANSPORTADORA", "TRANSP", "LOGISTICA", "ENVIO"]
    )
    col_nf = encontrar_coluna_exata(
        df,
        [
            "NF",
            "NOTA FISCAL",
            "N° NF",
            "Nº NF",
            "NUMERO NF",
            "NUMERO DA NF",
        ],
    )
    col_descricao = encontrar_coluna_exata(
        df,
        [
            "DESCRICAO",
            "DESCRIÇÃO",
            "PROBLEMA",
            "OCORRENCIA",
            "OCORRÊNCIA",
            "OBSERVACAO",
            "OBSERVAÇÃO",
        ],
    )
    col_status = encontrar_coluna_exata(
        df,
        ["STATUS", "SITUACAO", "SITUAÇÃO"],
        excluir_substrings=["DATA"],
    )
    col_acao = encontrar_coluna_exata(
        df,
        ["ACAO", "AÇÃO", "ETAPA"],
        excluir_substrings=["DATA"],
    )
    if not col_acao:
      col_acao = encontrar_coluna_exata(
          df,
          ["ACAO", "AÇÃO", "STATUS", "ETAPA", "SITUACAO", "SITUAÇÃO"],
          excluir_substrings=["DATA"],
      )
    col_classificacao = encontrar_coluna_exata(
        df,
        [
            "CLASSIFICACAO",
            "CLASSIFICAÇÃO",
            "CATEGORIA",
            "MOTIVO CLASSIFICACAO",
            "MOTIVO CLASSIFICAÇÃO",
        ],
    )
    col_marketplace = encontrar_coluna_exata(
        df, ["MARKETPLACE", "LOJA", "CANAL", "LOJA__MARKETPLACE"]
    )
    col_data_mudanca = encontrar_coluna_exata(
        df,
        [
            "DATA DE MUDANCA",
            "DATA DE MUDANÇA",
            "DATA MUDANCA",
            "DATA MUDANÇA",
            "ULTIMA ATUALIZACAO",
            "DATA ATUALIZACAO",
        ],
    )
    col_id_email = encontrar_coluna_exata(
        df,
        [
            "ID EMAIL",
            "ID E-MAIL",
            "ID_EMAIL",
            "ID_E_MAIL",
        ],
    )

    registros = []
    for _, row in df.iterrows():
      pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
      comprador_val = limpar_texto(row[col_comprador]) if col_comprador else ""
      transp_val = (
          limpar_texto(row[col_transportadora]) if col_transportadora else ""
      )
      nf_val = limpar_identificador(row[col_nf]) if col_nf else ""
      descricao_val = limpar_texto(row[col_descricao]) if col_descricao else ""
      status_raw = limpar_texto(row[col_status]) if col_status else ""
      status_norm = remover_acentos(status_raw)
      acao_raw = limpar_texto(row[col_acao]) if col_acao else ""
      classificacao_raw = (
          limpar_texto(row[col_classificacao]) if col_classificacao else ""
      )
      mp_raw = limpar_texto(row[col_marketplace]) if col_marketplace else ""
      data_mudanca_val = (
          limpar_texto(row[col_data_mudanca]) if col_data_mudanca else ""
      )
      id_email_val = limpar_texto(row[col_id_email]) if col_id_email else ""

      if not pedido_val and not comprador_val and not descricao_val:
        continue

      # Regra integrada do Gerar_Impactos 2: filtrar estritamente Status == 'PROBLEMA'
      if status_norm != "PROBLEMA":
        continue

      mp_padrao = mapear_marketplace_tratativas(mp_raw)
      acao_padrao = mapear_acao_tratativas(acao_raw)
      classificacao_final = (
          classificacao_raw
          if classificacao_raw
          else classificar_descricao_falha_entrega(descricao_val)
      )

      registros.append({
          "pedido": pedido_val,
          "comprador": comprador_val,
          "transportadora": transp_val,
          "nf": nf_val,
          "descricao": descricao_val,
          "status_raw": status_raw,
          "status": status_norm,
          "acao_raw": acao_raw,
          "acao": acao_padrao,
          "classificacao_raw": classificacao_raw,
          "classificacao": classificacao_final,
          "marketplace_raw": mp_raw,
          "marketplace": mp_padrao,
          "data_mudanca": data_mudanca_val,
          "id_email": id_email_val,
      })

    return registros
  except Exception as e:
    print(f"Aviso ao ler Tratativas Clientes: {e}")
    return []


def processar_notion_trats_atrasos():
  try:
    df = parse_csv_dinamico(
        URL_CSV_NOTION_TRATS,
        ["PEDIDO", "TRANSPORTADORA", "MARKETPLACE", "STATUS"],
        default_header_idx=0,
    )
    print("COLUNAS NOTION_TRATS (ATRASOS):", list(df.columns))

    col_pedido = encontrar_coluna_exata(
        df,
        [
            "N° PEDIDO",
            "Nº PEDIDO",
            "NO PEDIDO",
            "N PEDIDO",
            "NUMERO DO PEDIDO",
            "ID DO PEDIDO",
            "PEDIDO",
        ],
    )
    col_nf = encontrar_coluna_exata(
        df,
        [
            "NF",
            "NOTA FISCAL",
            "N° NF",
            "Nº NF",
            "NUMERO NF",
            "NUMERO DA NF",
        ],
    )
    col_transportadora = encontrar_coluna_exata(
        df, ["TRANSPORTADORA", "TRANSP", "LOGISTICA", "ENVIO"]
    )
    col_descricao = encontrar_coluna_exata(
        df,
        [
            "DESCRICAO",
            "DESCRIÇÃO",
            "PROBLEMA",
            "OCORRENCIA",
            "OCORRÊNCIA",
            "OBSERVACAO",
            "OBSERVAÇÃO",
        ],
    )
    col_status = encontrar_coluna_exata(
        df,
        ["STATUS", "SITUACAO", "SITUAÇÃO"],
        excluir_substrings=["DATA"],
    )
    col_acao = encontrar_coluna_exata(
        df,
        ["ACAO", "AÇÃO", "ETAPA"],
        excluir_substrings=["DATA"],
    )
    if not col_acao:
      col_acao = encontrar_coluna_exata(
          df,
          ["ACAO", "AÇÃO", "STATUS", "ETAPA", "SITUACAO", "SITUAÇÃO"],
          excluir_substrings=["DATA"],
      )
    col_data_acao = encontrar_coluna_exata(
        df,
        [
            "DATA DA ACAO",
            "DATA DA AÇÃO",
            "DATA ACAO",
            "DATA AÇÃO",
            "DATA_DA_ACAO",
            "DATA_ACAO",
        ],
    )
    col_data_status = encontrar_coluna_exata(
        df,
        [
            "DATA DO STATUS",
            "DATA STATUS",
            "DATA_DO_STATUS",
            "DATA_STATUS",
            "DATA DE MUDANCA",
            "DATA DE MUDANÇA",
            "ULTIMA ATUALIZACAO",
        ],
    )
    col_marketplace = encontrar_coluna_exata(
        df, ["MARKETPLACE", "LOJA", "CANAL", "LOJA__MARKETPLACE"]
    )
    col_previsao_trans = encontrar_coluna_exata(
        df,
        [
            "PREVISAO TRANS.",
            "PREVISAO TRANS",
            "PREVISAO TRANSPORTADORA",
            "PREVISAO DA TRANSPORTADORA",
            "PREVISAO ENTREGA TRANSPORTADORA",
            "PREV. TRANS.",
            "PREV TRANS",
        ],
    )
    col_previsao_mkt = encontrar_coluna_exata(
        df,
        [
            "PREVISAO MKT.",
            "PREVISAO MKT",
            "PREVISAO MARKETPLACE",
            "PREVISAO DO MARKETPLACE",
            "PREVISAO ENTREGA MARKETPLACE",
            "PREV. MKT.",
            "PREV MKT",
        ],
    )
    col_nova_previsao = encontrar_coluna_exata(
        df,
        [
            "NOVA PREVISAO",
            "NOVA PREVISÃO",
            "NOVA_PREVISAO",
            "NOVA PREV",
            "NOVA PREV.",
        ],
        excluir_substrings=["DESCUMPRIDA"],
    )
    col_nova_previsao_descumprida = encontrar_coluna_exata(
        df,
        [
            "NOVA PREVISAO DESCUMPRIDA",
            "NOVA PREVISÃO DESCUMPRIDA",
            "NOVA_PREVISAO_DESCUMPRIDA",
            "PREVISAO DESCUMPRIDA",
            "PREVISÃO DESCUMPRIDA",
        ],
    )
    col_manual_status = encontrar_coluna_exata(
        df,
        [
            "MANUAL STATUS",
            "MANUAL_STATUS",
            "STATUS MANUAL",
            "STATUS_MANUAL",
        ],
    )
    col_id_email = encontrar_coluna_exata(
        df,
        [
            "ID EMAIL",
            "ID E-MAIL",
            "ID_EMAIL",
            "ID_E_MAIL",
        ],
    )

    registros = []
    for _, row in df.iterrows():
      status_raw = limpar_texto(row[col_status]) if col_status else ""
      status_norm = remover_acentos(status_raw)
      acao_raw = limpar_texto(row[col_acao]) if col_acao else ""
      acao_norm = mapear_acao_atraso(acao_raw)
      data_acao_val = limpar_texto(row[col_data_acao]) if col_data_acao else ""

      previsao_trans_val = (
          normalizar_data_br(row[col_previsao_trans])
          if col_previsao_trans
          else ""
      )
      previsao_mkt_val = (
          normalizar_data_br(row[col_previsao_mkt]) if col_previsao_mkt else ""
      )
      nova_previsao_val = (
          normalizar_data_br(row[col_nova_previsao])
          if col_nova_previsao
          else ""
      )
      nova_previsao_descumprida_val = (
          limpar_texto(row[col_nova_previsao_descumprida])
          if col_nova_previsao_descumprida
          else ""
      )
      id_email_val = limpar_texto(row[col_id_email]) if col_id_email else ""
      manual_status_val = limpar_texto(row[col_manual_status]) if col_manual_status else ""

      is_atraso = status_norm in ["ATRASO", "ATRASADO"]
      is_entregue_atraso = (status_norm == "ENTREGUE") and (
          acao_norm in ["ATRASO COBRADO", "NOVA PREVISAO"]
          or bool(data_acao_val)
          or (
              not acao_raw
              and (
                  bool(previsao_mkt_val)
                  or bool(previsao_trans_val)
                  or bool(nova_previsao_val)
              )
          )
      )
      is_manual_finalizado = bool(manual_status_val)

      if not is_atraso and not is_entregue_atraso and not is_manual_finalizado:
        continue

      pedido_val = limpar_identificador(row[col_pedido]) if col_pedido else ""
      nf_val = limpar_identificador(row[col_nf]) if col_nf else ""
      transp_val = (
          limpar_texto(row[col_transportadora]) if col_transportadora else ""
      )
      descricao_val = limpar_texto(row[col_descricao]) if col_descricao else ""
      data_status_val = (
          limpar_texto(row[col_data_status]) if col_data_status else ""
      )
      mp_raw = limpar_texto(row[col_marketplace]) if col_marketplace else ""

      if not pedido_val and not nf_val and not descricao_val:
        continue

      mp_padrao = mapear_marketplace_tratativas(mp_raw)

      registros.append({
          "pedido": pedido_val,
          "comprador": limpar_texto(row[col_comprador]) if col_comprador else "",
          "nf": nf_val,
          "transportadora": transp_val,
          "descricao": descricao_val,
          "status_raw": status_raw,
          "status": status_norm,
          "acao_raw": acao_raw,
          "acao": acao_norm,
          "data_acao": data_acao_val,
          "data_status": data_status_val,
          "previsao_trans": previsao_trans_val,
          "previsao_mkt": previsao_mkt_val,
          "nova_previsao": nova_previsao_val,
          "nova_previsao_descumprida": nova_previsao_descumprida_val,
          "id_email": id_email_val,
          "manual_status": manual_status_val,
          "marketplace_raw": mp_raw,
          "marketplace": mp_padrao,
      })

    return registros
  except Exception as e:
    print(f"Aviso ao ler Notion_Trats (Atrasos): {e}")
    return []


def process_notion_trats():
  """
  Função unificada equivalente ao process_notion_trats do Gerar_Impactos 2,
  retornando (tratativas_clientes, notion_trats_atrasos).
  """
  tratativas_clientes = processar_tratativas_clientes()
  notion_trats_atrasos = processar_notion_trats_atrasos()
  return tratativas_clientes, notion_trats_atrasos


if __name__ == "__main__":
  notas_page_data = processar_notas_page()
  ml_data = processar_ml()
  amz_data = processar_amazon()
  aval_amz_data = processar_avaliacoes_amazon()
  via_data = processar_via()
  octadesk_dev_data, octadesk_sac_data, octadesk_envio_data, octadesk_todos_tickets_data = processar_octadesk()
  tratativas_clientes_data, notion_trats_atrasos_data = process_notion_trats()

  output = {
      "notas_page": notas_page_data,
      "ml": ml_data,
      "amazon": amz_data,
      "avaliacoes_amazon": aval_amz_data,
      "via": via_data,
      "octadesk_devolucao": octadesk_dev_data,
      "octadesk_sac": octadesk_sac_data,
      "octadesk_envio_produto": octadesk_envio_data,
      "octadesk_todos_tickets": octadesk_todos_tickets_data,
      "tratativas_clientes": tratativas_clientes_data,
      "notion_trats_atrasos": notion_trats_atrasos_data,
  }

  with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

  print(
      f"Concluído: {len(notas_page_data)} Notas_Page | {len(ml_data)} ML |"
      f" {len(amz_data)} Amazon | {len(aval_amz_data)} Avaliações Amazon |"
      f" {len(via_data)} VIA | {len(octadesk_dev_data)} OctaDesk Devolução |"
      f" {len(octadesk_sac_data)} OctaDesk SAC | {len(octadesk_envio_data)}"
      " OctaDesk Envio de Produto |"
      f" {len(tratativas_clientes_data)} Tratativas Clientes (Status=PROBLEMA) |"
      f" {len(notion_trats_atrasos_data)} Atrasos Notion_Trats"
  )
