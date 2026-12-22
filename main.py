#!/usr/bin/env python3

import json
import os
import sys
import uuid
from copy import deepcopy
from datetime import date, datetime, timezone
from pathlib import Path

print("Bem vindo a Biblioteca do Mago, o Inefável.\n")

# Carregando dados e preparando pontos para retorno
# O caminho é montado a partir deste arquivo, e não do diretório
# de trabalho, para o programa encontrar os dados em qualquer pasta.
raiz = Path(__file__).resolve().parent
pasta_dados = raiz / "dados"
configuracoes_arquivo = raiz / "configuracoes.json"


# Definindo a função de leitura das configurações, com padrão seguro
def carregar_configuracoes(arquivo=configuracoes_arquivo):
    """Lê o arquivo de configurações do Mago.

    Retorna o padrão quando o arquivo não pode ser lido ou o
    valor de arquivo_de_dados não é um nome de arquivo válido."""
    padrao = {"arquivo_de_dados": "dados.json"}
    try:
        with open(arquivo, "r") as f:
            config = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Configurações não lidas ({e}).\n"
              f"Usando arquivo de dados padrão: dados.json")
        return padrao
    if not isinstance(config, dict):
        return padrao
    nome = config.get("arquivo_de_dados")
    if not isinstance(nome, str) or not nome.strip():
        return padrao
    if Path(nome).name != nome:
        return padrao
    return config


# Definindo o arquivo de dados a partir das configurações
configuracoes = carregar_configuracoes()
biblioteca = pasta_dados / configuracoes["arquivo_de_dados"]


# Definindo a função de carregamento
def carregar(arquivo=biblioteca):
    """Carrega o arquivo da biblioteca do Mago.

    Self-contained com error handling e sys.exit. Termina o programa em qualquer erro."""
    try:
        with open(arquivo, "r") as f:
            dados_carregados = json.load(f)
        print(f"Biblioteca carregada com sucesso a partir de "
              f"{arquivo.resolve()}.\n")
        return dados_carregados
    except OSError as e:
        sys.exit(f"Ocorreu um erro durante o carregamento do arquivo: {arquivo.resolve()}:\n\n{e}")
    except json.JSONDecodeError as e:
        sys.exit(f"{arquivo.resolve()} corrompido na linha {e.lineno}: {e.msg}")
    except Exception as e:
        sys.exit(f"Ocorreu um erro:\n\n{e}")


# Definindo a função de criação de snapshots
def criar_snapshot(dados_entrada, historico_snapshots, limite=10):
    """Guarda até n snapshots que podem ser utilizados sob demanda.

    Automaticamente apaga o mais antigo com `pop(0)` ao superar o limite estabelecido."""
    snapshot_removido = False
    historico_snapshots.append(deepcopy(dados_entrada))
    if len(historico_snapshots) > limite:
        historico_snapshots.pop(0)
        snapshot_removido = True
    if snapshot_removido == True:
        print(f"Snapshot criado. Entrada mais antiga removida.\n{len(historico_snapshots)} snapshots existentes.")
    elif len(historico_snapshots) == 1:
        print(f"Snapshot criado.\n1 snapshot existente.")
    else:
        print(f"Snapshot criado.\n{len(historico_snapshots)} snapshots existentes.")


# Definindo a função de reversão para algum snapshot
def carregar_snapshot(dados_atuais, menu="n", i=0):
    """Carrega uma snapshot.

    Permite exibição e escolha direta das opções de snapshot pelo parâmetro 'menu' (s/n)."""
    cancelamento = False
    while True:
        if menu in ("s", "y"):
            for i, valores in enumerate(snapshots):
                print(i, "- ", valores, "\n")
            try:
                i = int(input("Insira qual snapshot deseja restaurar: "))
            except ValueError:
                cancelamento = True  # Interpretando inputs vazios como tentativa de saída
                break
            break
        elif menu == "n":
            break
        else:
            print("Resposta inválida.")
    try:
        if cancelamento == False:
            dados_atuais[:] = deepcopy(snapshots[i])  # Sem o slicing, é interpretado como variável local nesse caso
            print(f"Snapshot {i} carregado com sucesso.")
            criar_snapshot(dados, snapshots)  # Atualiza a lista de snapshots. Cria duplicidade,
            # mas preserva histórico correto
        else:
            print("Carregamento cancelado.")
            return
    except IndexError:
        print(f"O snapshot {i} não existe.")
        return
    except Exception as e:
        print(f"Ocorreu um erro durante o carregamento do snapshot {i}:\n\n{e}")
        return


# Definindo a função de verificação de dados vazios
def verificar_vazia(entradas):
    """Retorna True quando nenhuma entrada foi carregada."""
    return not entradas


# Definindo a função de aviso para dados vazios
def avisar_vazia():
    """Orienta sobre o arquivo de configurações.

    Apenas imprime a orientação: não encerra o programa nem
    altera qualquer arquivo."""
    print("Nenhuma entrada registrada na biblioteca.\n")
    print("Para alterar o arquivo contendo os dados, "
          "edite configuracoes.json.\n")


# Definindo a função de normalização das entradas
def normalizar_entradas(entradas):
    """Completa os padrões das entradas carregadas.

    O arquivo pode omitir campos ainda não informados; em
    memória, toda entrada passa a ter o mesmo esquema."""
    for entrada in entradas:
        if not entrada.get("id"):
            entrada["id"] = str(uuid.uuid7())
        entrada.setdefault("tags", [])
        entrada.setdefault("leituras", [])
        for leitura in entrada["leituras"]:
            leitura.setdefault("inicio", None)
            leitura.setdefault("fim", None)
            leitura.setdefault("pausas", [])
            for pausa in leitura["pausas"]:
                pausa.setdefault("retornado", None)


# Preparando pontos para retorno
dados = carregar()
normalizar_entradas(dados)
vazia = verificar_vazia(dados)
if vazia:
    avisar_vazia()
snapshots = []
criar_snapshot(dados, snapshots)

# Criando uma exibição dos livros inseridos recentemente na biblioteca
if not vazia:
    livros_recentes = []
    for d in dados[-1: -6: -1]:  # 5 últimos itens, do mais novo para o mais antigo.
        livros_recentes.append(f"{d["autor"]} - {d["nome"]}")
    print(f"\nAs aquisições mais recentes da Biblioteca do Mago:\n")
    for lr in livros_recentes:
        print(f"- {lr}")

# Variáveis utilizadas em diversas funções
mensagem_salvar = '\nUtilize a função "salvar_modificacoes()" para tornar as modificações permanentes.'


# Função que permitirá cálculos de datas antes do salvamento
def inserir_data(data):
    """Converte uma string de data para formato ISO (AAAA-MM-DD).

    Permite novas tentativas caso ocorra algum ValueError."""
    while True:
        if data == "":
            return None
        try:
            return date.fromisoformat(data)
        except ValueError:
            data = input("Data inválida. Tente novamente com o formato ISO (AAAA-MM-DD): ")


# Função de preparação dos dados para serem inseridos no JSON
def para_json(valor):
    """Tenta converter algum valor para uma data de formato ISO (AAAA-MM-DD).

    Retorna Null caso nada seja inserido.

    Quebra em qualquer entrada que não seja possível converter para o formato ISO.
    A preparação dos dados de entrada já elimina essa possibilidade."""
    if valor:
        return valor.isoformat()
    else:
        return valor


# Definindo a função de validação da ordem das datas
def validar_entrada(entrada):
    """Confere o id e a ordem cronológica das leituras e pausas.

    Retorna uma lista de problemas; lista vazia é entrada válida."""
    erros = []
    id_valor = entrada.get("id")
    if not id_valor:
        erros.append("Entrada sem id")
    else:
        try:
            if uuid.UUID(str(id_valor)).version != 7:
                erros.append(f"Id não é UUIDv7: {id_valor}")
        except (ValueError, TypeError, AttributeError):
            erros.append(f"Id inválido: {id_valor}")
    eventos = []
    leituras = entrada.get("leituras", [])
    for i, leitura in enumerate(leituras, 1):
        if not leitura:
            erros.append(f"Leitura {i} está vazia")
            continue
        if leitura.get("inicio"):
            eventos.append((leitura["inicio"], f"início da leitura {i}"))
        pausas = leitura.get("pausas", [])
        for j, pausa in enumerate(pausas, 1):
            rotulo = f"interrupção {j} da leitura {i}"
            if pausa.get("interrompido"):
                eventos.append((pausa["interrompido"], rotulo))
            else:
                erros.append(f"Pausa {j} da leitura {i} não tem "
                             "data de interrupção")
            if pausa.get("retornado"):
                eventos.append((pausa["retornado"],
                                f"retorno da interrupção {j} da leitura {i}"))
            elif j < len(pausas):
                erros.append(f"Pausa {j} da leitura {i} está aberta, "
                             "mas há pausas depois dela")
        if leitura.get("fim"):
            eventos.append((leitura["fim"], f"fim da leitura {i}"))
            if any(not p.get("retornado") for p in pausas):
                erros.append(f"Leitura {i} tem fim com pausa aberta")
        if i < len(leituras) and not leitura.get("fim"):
            erros.append(f"Leitura {i} não foi finalizada antes "
                         f"da leitura {i + 1}")
    convertidos = []
    for texto, rotulo in eventos:
        try:
            convertidos.append((date.fromisoformat(texto), rotulo, texto))
        except (ValueError, TypeError):
            erros.append(f"Data inválida em {rotulo}: {texto}")
    for anterior, atual in zip(convertidos, convertidos[1:]):
        if atual[0] < anterior[0]:
            erros.append(f"{atual[1]} ({atual[2]}) é anterior a "
                         f"{anterior[1]} ({anterior[2]})")
    return erros


# Definindo a função de exibição de uma entrada
def imprimir_entrada(entrada):
    """Exibe nome, autor, tags, leituras e pausas registradas."""
    for chave, valor in entrada.items():
        if chave == "id":
            continue  # Id não faz parte da exibição para o usuário
        if valor is None or valor == []:
            continue  # Para evitar impressões de valores não registrados
        if chave == "leituras":
            for i, leitura in enumerate(valor, 1):
                print(f"Leitura {i}:")
                for campo, data in leitura.items():
                    if data is None or data == []:
                        continue
                    if campo == "pausas":
                        for j, pausa in enumerate(data, 1):
                            itens = ", ".join(
                                f"{c}: {v}" for c, v in pausa.items()
                                if v is not None)
                            print(f"  Pausa {j}: {itens}")
                    else:
                        print(f"  {campo.capitalize()}: {data}")
            continue
        if isinstance(valor, list):  # Checa se valor é uma lista
            valor = ", ".join(valor)
        print(f"{chave.capitalize()}: {valor}")


# Definindo a função que extrai a data de registro do id
def data_de_registro(entrada):
    """Retorna o instante gravado nos 48 bits iniciais do UUIDv7."""
    try:
        milissegundos = uuid.UUID(str(entrada["id"])).int >> 80
    except (KeyError, TypeError, ValueError, AttributeError):
        return "data desconhecida"
    instante = datetime.fromtimestamp(
        milissegundos / 1000, tz=timezone.utc).astimezone()
    return instante.isoformat(timespec="milliseconds")


# Definindo a função de correção de datas de uma entrada
def corrigir_datas(entrada):
    """Edita datas de leituras e pausas até o usuário terminar.

    Enter no número da leitura encerra; Enter na nova data de um
    campo o remove. Não valida sozinha: quem chama confere o
    resultado com validar_entrada."""
    normalizar_entradas([entrada])
    while True:
        print("\nDados atuais:")
        imprimir_entrada(entrada)
        resposta = input("\nQual leitura deseja corrigir? "
                         "(número ou Enter para terminar): ")
        if resposta == "":
            break
        try:
            numero = int(resposta)
        except ValueError:
            print("Resposta inválida.")
            continue
        if not 1 <= numero <= len(entrada["leituras"]):
            print("Resposta inválida.")
            continue
        leitura = entrada["leituras"][numero - 1]
        campo = input("Qual campo deseja corrigir? "
                      "(inicio/fim/pausa): ")
        if campo in ("inicio", "fim"):
            nova = inserir_data(input(f"Nova data de {campo} "
                                      "(Enter remove o campo): "))
            if nova is None:
                leitura.pop(campo, None)
            else:
                leitura[campo] = para_json(nova)
        elif campo == "pausa":
            if not leitura["pausas"]:
                print("Esta leitura não tem pausas registradas.")
                continue
            resposta_pausa = input("Qual pausa deseja corrigir? "
                                   "(número): ")
            try:
                numero_pausa = int(resposta_pausa)
            except ValueError:
                print("Resposta inválida.")
                continue
            if not 1 <= numero_pausa <= len(leitura["pausas"]):
                print("Resposta inválida.")
                continue
            pausa = leitura["pausas"][numero_pausa - 1]
            subcampo = input("Qual campo da pausa? "
                             "(interrompido/retornado): ")
            if subcampo not in ("interrompido", "retornado"):
                print("Resposta inválida.")
                continue
            nova = inserir_data(
                input(f"Nova data de {subcampo} "
                      "(Enter remove o campo): "))
            if nova is None:
                pausa.pop(subcampo, None)
            else:
                pausa[subcampo] = para_json(nova)
        else:
            print("Resposta inválida.")


# Definindo a função de pesquisa de entradas por critérios
def pesquisar_entrada(nome="", autor="", id_buscado="", tags=(),
                      entradas=None):
    """Retorna as entradas que atendem a todos os critérios dados.

    Parâmetros:
        entradas: lista de dicionários, um por entrada, no
            formato usado na biblioteca (chaves como "id",
            "nome", "autor" e "tags"). Se for omitida ou
            None, a pesquisa usa a lista global `dados`;
            uma lista vazia retorna [].
        nome, autor, id_buscado, tags: critérios opcionais. Critério
            vazio não filtra; chave ausente numa entrada é
            tratada como valor vazio. `tags` aceita uma tag
            em texto ou uma coleção de tags.

    Nome, autor, id_buscado e tags são comparados sem caixa e sem
    espaços nas pontas; com várias tags, a entrada precisa
    contê-las todas. O retorno é uma lista nova com
    referências aos dicionários encontrados."""
    if entradas is None:
        entradas = dados
    if isinstance(tags, str):
        tags = (tags,) if tags else ()
    nome_chave = str(nome).strip().casefold()
    autor_chave = str(autor).strip().casefold()
    id_chave = str(id_buscado).strip().casefold()
    tags_chave = {str(tag).strip().casefold() for tag in tags
                  if str(tag).strip()}
    resultados = []
    for entrada in entradas:
        if id_chave and str(entrada.get("id", "")).casefold() != id_chave:
            continue
        if nome_chave:
            nome_entrada = str(entrada.get("nome", "")).strip().casefold()
            if nome_entrada != nome_chave:
                continue
        if autor_chave:
            autor_entrada = str(entrada.get("autor", "")).strip().casefold()
            if autor_entrada != autor_chave:
                continue
        if tags_chave:
            tags_entrada = entrada.get("tags", [])
            if not isinstance(tags_entrada, list):
                continue
            conjunto = {str(tag).strip().casefold()
                        for tag in tags_entrada}
            if not tags_chave.issubset(conjunto):
                continue
        resultados.append(entrada)
    return resultados


# Definindo a função de busca de entradas duplicadas
def encontrar_duplicatas(entrada, entradas):
    """Retorna entradas com o mesmo nome e autor da entrada dada."""
    autor = entrada.get("autor", "").strip().casefold()
    encontradas = pesquisar_entrada(
        nome=entrada.get("nome", ""), entradas=entradas)
    return [e for e in encontradas
            if e.get("autor", "").strip().casefold() == autor]


# Definindo a função de correção de nome e autor de uma entrada
def corrigir_identidade(entrada):
    """Substitui nome e/ou autor; Enter mantém o valor atual."""
    nome = input(f"Nome [{entrada['nome']}]: ")
    if nome:
        entrada["nome"] = nome
    autor = input(f"Autor [{entrada['autor']}]: ")
    if autor:
        entrada["autor"] = autor


# Definindo a função de busca do índice de uma entrada pelo id
def encontrar_indice_por_id(id_buscado, entradas):
    """Retorna o índice da entrada com o id dado, ou None."""
    if not id_buscado:
        return None
    for i, entrada in enumerate(entradas):
        if entrada.get("id") == id_buscado:
            return i
    return None


# Funções auxiliares da edição por patch, sem interação
def _normalizar_indice(valor):
    """Converte índice inteiro ou texto numérico; senão, None."""
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor.strip())
    return None


def _valores_de_tags(valores, caminho, erros):
    """Aceita uma tag ou uma coleção de tags; senão, lista vazia."""
    if isinstance(valores, str):
        return [valores]
    if isinstance(valores, (list, tuple, set)):
        return list(valores)
    erros.append(f"{caminho}: esperado texto ou lista de textos")
    return []


def _aplicar_tags(tags_atuais, alteracoes, caminho, erros):
    """Aplica substituição ou diretivas adicionar/remover às tags."""
    atuais = list(tags_atuais) if isinstance(tags_atuais, list) else []
    if alteracoes is None:
        return []
    if isinstance(alteracoes, (str, list, tuple, set)):
        brutos = _valores_de_tags(alteracoes, caminho, erros)
        resultado, vistos = [], set()
        for bruto in brutos:
            if not isinstance(bruto, str) or not bruto.strip():
                erros.append(f"{caminho}: tag inválida: {bruto!r}")
                continue
            chave = bruto.strip().casefold()
            if chave not in vistos:
                vistos.add(chave)
                resultado.append(bruto.strip())
        return resultado
    if not isinstance(alteracoes, dict):
        erros.append(f"{caminho}: esperado lista ou diretivas")
        return atuais
    for chave in sorted(set(alteracoes) - {"adicionar", "remover"},
                        key=str):
        erros.append(f"{caminho}: diretiva desconhecida: {chave}")
    resultado = list(atuais)
    for bruto in _valores_de_tags(alteracoes.get("remover", []),
                                  f"{caminho}.remover", erros):
        if not isinstance(bruto, str) or not bruto.strip():
            erros.append(f"{caminho}.remover: tag inválida: {bruto!r}")
            continue
        alvo = bruto.strip().casefold()
        restantes = [t for t in resultado
                     if not (isinstance(t, str)
                             and t.strip().casefold() == alvo)]
        if len(restantes) == len(resultado):
            erros.append(f"{caminho}.remover: tag não encontrada: "
                         f"{bruto}")
        resultado = restantes
    for bruto in _valores_de_tags(alteracoes.get("adicionar", []),
                                  f"{caminho}.adicionar", erros):
        if not isinstance(bruto, str) or not bruto.strip():
            erros.append(f"{caminho}.adicionar: tag inválida: {bruto!r}")
            continue
        if bruto.strip().casefold() not in {
            t.strip().casefold() for t in resultado
            if isinstance(t, str)}:
            resultado.append(bruto.strip())
    return resultado


def _definir_data(alvo, campo, valor, caminho, erros):
    """Define uma data opcional; None remove a chave esparsa."""
    if valor is None:
        alvo.pop(campo, None)
    elif isinstance(valor, str):
        alvo[campo] = valor
    else:
        erros.append(f"{caminho}.{campo}: esperado texto ou None")


def _validar_nova_pausa(pausa, caminho, erros):
    """Confere a forma de uma pausa nova ou substituta."""
    if not isinstance(pausa, dict):
        erros.append(f"{caminho}: esperado objeto de pausa")
        return
    for chave in sorted(set(pausa) - {"interrompido", "retornado"},
                        key=str):
        erros.append(f"{caminho}: campo desconhecido: {chave}")
    for campo in ("interrompido", "retornado"):
        if campo in pausa and pausa[campo] is not None \
                and not isinstance(pausa[campo], str):
            erros.append(f"{caminho}.{campo}: esperado texto ou None")
    if not pausa.get("interrompido"):
        erros.append(f"{caminho}: pausa exige a data de interrompido")


def _validar_nova_leitura(leitura, caminho, erros):
    """Confere a forma de uma leitura nova ou substituta."""
    if not isinstance(leitura, dict):
        erros.append(f"{caminho}: esperado objeto de leitura")
        return
    for chave in sorted(set(leitura)
                        - {"inicio", "fim", "pausas"}, key=str):
        erros.append(f"{caminho}: campo desconhecido: {chave}")
    for campo in ("inicio", "fim"):
        if campo in leitura and leitura[campo] is not None \
                and not isinstance(leitura[campo], str):
            erros.append(f"{caminho}.{campo}: esperado texto ou None")
    pausas = leitura.get("pausas", [])
    if pausas is None:
        return
    if not isinstance(pausas, list):
        erros.append(f"{caminho}.pausas: esperado lista")
        return
    for i, pausa in enumerate(pausas):
        _validar_nova_pausa(pausa, f"{caminho}.pausas[{i}]", erros)
    if not leitura.get("inicio") and not leitura.get("fim") \
            and not leitura.get("pausas"):
        erros.append(f"{caminho}: leitura sem nenhum fato registrado")


def _aplicar_diretivas(itens, alteracoes, caminho, erros,
                       aplicar, validar_novo):
    """Aplica lista substituta ou diretivas adicionar/alterar/remover.

    Índices de alterar/remover se referem à coleção original,
    antes dos acréscimos desta chamada."""
    originais = itens if isinstance(itens, list) else []
    if alteracoes is None:
        return []
    if isinstance(alteracoes, list):
        for i, item in enumerate(alteracoes):
            validar_novo(item, f"{caminho}[{i}]", erros)
        return deepcopy(alteracoes)
    if not isinstance(alteracoes, dict):
        erros.append(f"{caminho}: esperado lista ou diretivas")
        return deepcopy(originais)
    for chave in sorted(set(alteracoes)
                        - {"adicionar", "alterar", "remover"}, key=str):
        erros.append(f"{caminho}: diretiva desconhecida: {chave}")
    resultado = deepcopy(originais)
    alterar = alteracoes.get("alterar", {})
    if not isinstance(alterar, dict):
        erros.append(f"{caminho}.alterar: esperado objeto por índice")
        alterar = {}
    patches = {}
    for chave, patch_item in alterar.items():
        indice = _normalizar_indice(chave)
        if indice is None or not 0 <= indice < len(originais):
            erros.append(f"{caminho}.alterar: índice inválido: {chave!r}")
        elif indice in patches:
            erros.append(f"{caminho}.alterar: índice repetido: {indice}")
        else:
            patches[indice] = patch_item
    remover = alteracoes.get("remover", [])
    if not isinstance(remover, list):
        erros.append(f"{caminho}.remover: esperado lista de índices")
        remover = []
    indices_remover: set[int] = set()
    for bruto in remover:
        indice = _normalizar_indice(bruto)
        if indice is None or not 0 <= indice < len(originais):
            erros.append(f"{caminho}.remover: índice inválido: {bruto!r}")
        elif indice in indices_remover:
            erros.append(f"{caminho}.remover: índice repetido: {indice}")
        else:
            indices_remover.add(indice)
    conflito = set(patches) & indices_remover
    for indice in sorted(conflito):
        erros.append(f"{caminho}: índice alterado e removido: {indice}")
    for indice, patch_item in patches.items():
        if indice not in conflito:
            aplicar(resultado[indice], patch_item,
                    f"{caminho}[{indice}]", erros)
    for indice in sorted(indices_remover, reverse=True):
        del resultado[indice]
    adicionar = alteracoes.get("adicionar", [])
    if not isinstance(adicionar, list):
        erros.append(f"{caminho}.adicionar: esperado lista")
    else:
        for i, item in enumerate(adicionar):
            validar_novo(item, f"{caminho}.adicionar[{i}]", erros)
        resultado.extend(deepcopy(adicionar))
    return resultado


def _aplicar_pausa(pausa, alteracoes, caminho, erros):
    """Aplica um patch a uma pausa existente, na cópia de trabalho."""
    if not isinstance(alteracoes, dict):
        erros.append(f"{caminho}: esperado objeto de alterações")
        return
    for chave in sorted(set(alteracoes)
                        - {"interrompido", "retornado"}, key=str):
        erros.append(f"{caminho}: campo desconhecido: {chave}")
    for campo in ("interrompido", "retornado"):
        if campo in alteracoes:
            _definir_data(pausa, campo, alteracoes[campo],
                          caminho, erros)


def _aplicar_leitura(leitura, alteracoes, caminho, erros):
    """Aplica um patch a uma leitura existente, na cópia de trabalho."""
    if not isinstance(alteracoes, dict):
        erros.append(f"{caminho}: esperado objeto de alterações")
        return
    for chave in sorted(set(alteracoes)
                        - {"inicio", "fim", "pausas"}, key=str):
        erros.append(f"{caminho}: campo desconhecido: {chave}")
    for campo in ("inicio", "fim"):
        if campo in alteracoes:
            _definir_data(leitura, campo, alteracoes[campo],
                          caminho, erros)
    if "pausas" in alteracoes:
        leitura["pausas"] = _aplicar_diretivas(
            leitura.get("pausas") or [], alteracoes["pausas"],
            f"{caminho}.pausas", erros, _aplicar_pausa,
            _validar_nova_pausa)


# Definindo a função de edição de uma entrada por patch
def editar_entrada(id_buscado, alteracoes, salvar=True,
                   permitir_duplicata=False):
    """Edita uma entrada existente por patch, sem interação.

    Localiza a entrada pelo id em `dados` e aplica
    `alteracoes` numa cópia; só substitui a entrada se a
    cópia normalizada passar na validação. Chave ausente
    no patch mantém o valor atual.

    Formato de `alteracoes`:
        nome/autor: texto não vazio que substitui o atual;
        tags: lista substituta ou {"adicionar": [...],
            "remover": [...]} (remoção por valor);
        leituras/pausas: lista substituta ou diretivas
            "adicionar"/"alterar"/"remover", com índices
            da coleção como encontrada, antes do patch;
        datas em leitura/pausa: texto define, None remove.

    `id` não pode aparecer nas alterações. Com
    `permitir_duplicata` falso (padrão), mudar nome/autor
    para um par já usado por outra entrada é rejeitado.

    Retorno: {"aplicado_em_memoria", "salvo_no_arquivo",
    "id_da_entrada", "entrada_resultante",
    "mensagens_de_erro", "ids_das_entradas_duplicadas"}.
    "aplicado_em_memoria" indica aplicação em `dados`;
    "salvo_no_arquivo" indica persistência quando `salvar`
    é verdadeiro. "entrada_resultante" é a cópia esparsa
    após a operação; em caso de erro, é a entrada atual
    inalterada (ou None, se não localizada).
    "ids_das_entradas_duplicadas" lista os ids de outras
    entradas com o mesmo nome+autor da resultante."""

    def resposta(aplicado_em_memoria, entrada, mensagens_de_erro,
                 ids_duplicadas=(), salvo_no_arquivo=False):
        return {"aplicado_em_memoria": aplicado_em_memoria,
                "salvo_no_arquivo": salvo_no_arquivo,
                "id_da_entrada": id_buscado,
                "entrada_resultante": esparsar(entrada)
                if entrada is not None else None,
                "mensagens_de_erro": list(mensagens_de_erro),
                "ids_das_entradas_duplicadas": list(ids_duplicadas)}

    if not isinstance(id_buscado, str) or not id_buscado.strip():
        return resposta(False, None,
                        [f"Id inválido para edição: {id_buscado!r}"])
    chave = id_buscado.strip().casefold()
    encontradas = [(i, e) for i, e in enumerate(dados)
                   if isinstance(e, dict)
                   and str(e.get("id", "")).casefold() == chave]
    if not encontradas:
        return resposta(False, None,
                        [f"Entrada não encontrada para o id: {id_buscado}"])
    if len(encontradas) > 1:
        indices = [i for i, _ in encontradas]
        return resposta(False, None,
                        [f"Id duplicado na coleção nos índices: "
                         f"{indices}"])
    indice, atual = encontradas[0]
    if not isinstance(alteracoes, dict):
        return resposta(False, deepcopy(atual),
                        ["Alterações devem ser um objeto (dict)"])
    erros = []
    if "id" in alteracoes:
        erros.append("id: o identificador é imutável e não pode "
                     "aparecer nas alterações")
    for chave_erro in sorted(set(alteracoes)
                             - {"nome", "autor", "tags", "leituras",
                                "id"}, key=str):
        erros.append(f"Campo não editável: {chave_erro}")
    copia = deepcopy(atual)
    for campo in ("nome", "autor"):
        if campo in alteracoes:
            valor = alteracoes[campo]
            if not isinstance(valor, str) or not valor.strip():
                erros.append(f"{campo}: texto não vazio obrigatório")
            else:
                copia[campo] = valor
    if "tags" in alteracoes:
        copia["tags"] = _aplicar_tags(copia.get("tags"), alteracoes["tags"],
                                      "tags", erros)
    if "leituras" in alteracoes:
        copia["leituras"] = _aplicar_diretivas(
            copia.get("leituras") or [], alteracoes["leituras"],
            "leituras", erros, _aplicar_leitura, _validar_nova_leitura)
    if erros:
        return resposta(False, deepcopy(atual), erros)
    normalizar_entradas([copia])
    erros = validar_entrada(copia)
    if str(copia.get("id", "")).casefold() != chave:
        erros.append("id: a edição não pode alterar o identificador")
    duplicatas = []
    if not erros and not permitir_duplicata:
        par_atual = (str(atual.get("nome", "")).strip().casefold(),
                     str(atual.get("autor", "")).strip().casefold())
        par_novo = (str(copia.get("nome", "")).strip().casefold(),
                    str(copia.get("autor", "")).strip().casefold())
        if par_novo != par_atual:
            duplicatas = [e for e in encontrar_duplicatas(copia, dados)
                          if e is not atual]
            if duplicatas:
                erros.append("A edição criaria uma entrada duplicada "
                             "(mesmo nome e autor de outra entrada)")
    if erros:
        return resposta(False, deepcopy(atual), erros,
                        [e.get("id") for e in duplicatas])
    dados[indice] = copia
    criar_snapshot(dados, snapshots)
    salvou_no_arquivo = False
    if salvar:
        salvou_no_arquivo = salvar_modificacoes()
        if not salvou_no_arquivo:
            erros.append("Edição aplicada em memória, mas o "
                         "salvamento no arquivo falhou")
    return resposta(True, deepcopy(copia), erros,
                    salvo_no_arquivo=salvou_no_arquivo)


# Função para inserir novos dados em dados.json
def inserir_dados():
    """Cria e insere nos dados uma nova entrada.

    Não permite saída da função até seu final."""
    # Input dos dados a serem registrados
    nome = input("Insira o nome do livro: ")
    autor = input("Insira o autor do livro: ")
    # Inputs de tags individuais sequencialmente
    tags = []
    print("Insira uma tag por vez")
    while True:
        tag = input("Insira uma tag (Enter para sair): ")
        if tag == "":
            break
        tags.append(tag)  # Adiciona uma tag por vez na lista
    print("Cadastre as datas de leitura em formato ISO (AAAA-MM-DD). "
          "Pressione Enter para pular qualquer etapa.")
    leituras = []
    while True:
        leitura = {}
        inicio = inserir_data(
            input("Insira quando iniciou a leitura do livro: "))
        if inicio is not None:
            leitura["inicio"] = para_json(inicio)
        pausas = []
        while True:
            interrompido = inserir_data(
                input("Insira quando interrompeu a leitura do livro: "))
            if interrompido is None:
                break
            pausa = {"interrompido": para_json(interrompido)}
            retornado = inserir_data(
                input("Insira quando retornou a leitura do livro: "))
            if retornado is not None:
                pausa["retornado"] = para_json(retornado)
            pausas.append(pausa)
            if retornado is None:
                break
        if pausas:
            leitura["pausas"] = pausas
        fim = inserir_data(
            input("Insira quando finalizou a leitura do livro: "))
        if fim is not None:
            leitura["fim"] = para_json(fim)
        if not leitura:
            break
        leituras.append(leitura)
        continuar = True
        while True:
            outra = input("Deseja cadastrar outra leitura deste livro(s/n)?: ")
            if outra in ("s", "y"):
                break
            elif outra == "n":
                continuar = False
                break
            else:
                print("Resposta inválida.")
        if not continuar:
            break

    # Preparando inserção de dados
    # Só entram no registro os campos que receberam algum valor.
    insercao: dict = {"id": str(uuid.uuid7()), "nome": nome, "autor": autor}
    if tags:
        insercao["tags"] = tags
    if leituras:
        insercao["leituras"] = leituras

    erros = validar_entrada(insercao)
    while erros:
        print("Dados inválidos:")
        for erro in erros:
            print(f"- {erro}")
        corrigir = True
        while True:
            resposta = input("Deseja corrigir os dados inseridos(s/n)?: ")
            if resposta in ("s", "y"):
                break
            elif resposta == "n":
                corrigir = False
                break
            else:
                print("Resposta inválida.")
        if not corrigir:
            print("Inserção cancelada.")
            return
        corrigir_datas(insercao)
        erros = validar_entrada(insercao)

    duplicatas = encontrar_duplicatas(insercao, dados)
    while duplicatas:
        print("\nJá existe(m) entrada(s) com o mesmo nome e autor:")
        for i, duplicata in enumerate(duplicatas, 1):
            print(f"\nEntrada existente {i}:")
            imprimir_entrada(duplicata)
            print(f"Registrado em: {data_de_registro(duplicata)}")
        while True:
            resposta = input(
                "\nManter a inserção mesmo duplicada? "
                "(s prosseguir, n cancelar, c corrigir nome/autor): ")
            if resposta == "s":
                break
            elif resposta == "n":
                print("Inserção cancelada.")
                return
            elif resposta == "c":
                corrigir_identidade(insercao)
                break
            else:
                print("Resposta inválida.")
        if resposta == "s":
            break
        duplicatas = encontrar_duplicatas(insercao, dados)

    # Confirmando se os dados estão corretos diretamente com o usuário e os inserido caso estejam
    while True:
        print(f"Os dados que serão cadastrados são:\n")
        imprimir_entrada(insercao)
        confirmacao_insercao = input("\nEsses dados inseridos estão corretos(s/n)?: ")
        if confirmacao_insercao in ("s", "y"):  # or não é aplicável - criaria um truthy
            dados.append(insercao)
            print(f"O livro {insercao['autor']} - {insercao['nome']} foi inserido com sucesso.\n")
            criar_snapshot(dados, snapshots)
            print(mensagem_salvar)
            break
        elif confirmacao_insercao == "n":
            print("Inserção cancelada.")  # Posso criar algo melhor para editar o que
            # foi inserido caso a resposta seja "n"
            break
        else:  # Cobre o caso de respostas vazias; como em um enter acidental
            print("Resposta inválida.")


# Selecionando e removendo uma entrada dos dados
def remover_dados():
    """Remove uma ou mais entradas dos dados JSON.

    Solicita individualmente diversos livros para a remoção, procura matches com os dados, retorna a entradas
    encontradas e as não encontradas, solicita confirmação para a remoção dos encontrados, remove e cria um snapshot.
    Caso nenhum input seja entregue, nenhum alvo seja encontrado ou o usuário negue a remoção, a função é encerrada.

    Limitações conhecidas:
    - Não existe funcionalidade para alterar os alvos após input
    - Ids repetidos por edição manual do JSON fazem a remoção
      pelo id atingir a primeira ocorrência com aquele id"""

    # Criação dos alvos para remoção
    alvos = []  # Lista de critérios de pesquisa
    print("\nDigite nome e/ou autor do livro a ser removido, "
          "um alvo por vez.")
    print("Deixe um campo em branco para pesquisar só pelo outro; "
          "os dois em branco encerram a inserção de alvos.\n")
    while True:
        nome = input("Insira o nome do livro a ser removido "
                     "(Enter vazio se for usar só o autor): ")
        autor = input("Insira o autor do livro a ser removido "
                      "(Enter vazio se for usar só o nome): ")
        if nome == "" and autor == "":
            break
        alvos.append({"nome": nome, "autor": autor})

    # Procura dos alvos dentro dos dados existentes
    encontrado = []  # Lista de dicionários
    nao_encontrado = []  # Lista comum
    pulados = []  # Nomes encontrados, mas não selecionados
    ids_selecionados = []
    for alvo in alvos:
        rotulo = " - ".join(
            parte for parte in (alvo["autor"], alvo["nome"]) if parte)
        candidatas = [
            livro for livro in pesquisar_entrada(
                nome=alvo["nome"], autor=alvo["autor"], entradas=dados)
            if livro.get("id") not in ids_selecionados]
        if not candidatas:
            nao_encontrado.append(rotulo)
            continue
        if len(candidatas) == 1:
            escolhida = candidatas[0]
        else:
            print(f"\nForam encontradas {len(candidatas)} entradas "
                  f"para \"{rotulo}\":")
            chaves = [(c.get("nome", "").strip().casefold(),
                       c.get("autor", "").strip().casefold())
                      for c in candidatas]
            for numero, candidata in enumerate(candidatas, 1):
                if chaves.count(chaves[numero - 1]) > 1:
                    print(f"\nCandidato {numero}:")
                    imprimir_entrada(candidata)
                    print(f"Registrado em: {data_de_registro(candidata)}")
                else:
                    print(f'{numero}. {candidata["autor"]} - '
                          f'{candidata["nome"]} (registrado em '
                          f'{data_de_registro(candidata)})')
            numero = 0
            while True:
                escolha = input(
                    "\nQual candidato deseja remover? (número; "
                    "Enter pula este alvo; cancelar encerra tudo): "
                ).strip().casefold()
                if escolha == "":
                    break
                if escolha == "cancelar":
                    print("Remoção cancelada.")
                    return
                try:
                    numero = int(escolha)
                except ValueError:
                    print("Resposta inválida.")
                    continue
                if 1 <= numero <= len(candidatas):
                    break
                print("Resposta inválida.")
            if escolha == "":
                pulados.append(rotulo)
                continue
            escolhida = candidatas[numero - 1]
        ids_selecionados.append(escolhida.get("id"))
        encontrado.append({"id": escolhida.get("id"),
                           "autor": escolhida["autor"],
                           "nome": escolhida["nome"]})

    # Feedback dos resultados da procura
    cont_remocoes = 0  # Contagem de livros removidos
    if len(encontrado) > 0:  # Pelo menos um encontrado
        print("Foram encontrados os livros:")
        for e_livro in encontrado:
            print(f'- {e_livro["autor"]} - {e_livro["nome"]} '
                  f'(registrado em {data_de_registro(e_livro)})')
    if len(nao_encontrado) > 0:  # Pelo menos um não encontrado
        print("\nNÃO foram encontrados os livros:")
        for ne_livro in nao_encontrado:  # Utiliza o nome com a capitalização do usuário
            print(f"- {ne_livro}")
    if len(pulados) > 0:  # Encontrados, mas não selecionados
        print("\nEntradas encontradas, mas não selecionadas:")
        for p_livro in pulados:
            print(f"- {p_livro}")
    if len(encontrado) == 0:  # Nenhum selecionado, fim de operação
        print("Nenhuma entrada selecionada para remoção. "
              "Operação encerrada.")
        return

    # Confirmação e remoção dos alvos encontrados
    while True:
        seguir = input("Deseja prosseguir com a remoção dos livros encontrados (s/n)?")
        if seguir in ("s", "y"):
            for id_alvo in ids_selecionados:
                indice = encontrar_indice_por_id(id_alvo, dados)
                if indice is None:
                    continue
                removida = dados.pop(indice)
                cont_remocoes += 1
                print(f'O livro {removida["autor"]} - '
                      f'{removida["nome"]} foi removido com sucesso.')
            break
        elif seguir == "n":
            print("Remoção cancelada.")
            return
        else:  # Cobre o caso de respostas vazias; como em um enter acidental
            print("Resposta inválida.")

    # Mensagens finais e criação de snapshot automático
    if len(alvos) == 1:  # Em caso de remoção única
        print(f"\nO processo de remoção foi concluído e "
              f"{cont_remocoes} de {len(alvos)} livro foi removido.\n")
    elif len(alvos) > 1:  # Em caso de diversos alvos
        print(f"\nO processo de remoção foi concluído e "
              f"{cont_remocoes} de {len(alvos)} livros foram removidos.\n")
    criar_snapshot(dados, snapshots)  # Snapshot criado após as modificações
    print(mensagem_salvar)


# Definindo a função de remoção de valores vazios para o arquivo
def esparsar(valor):
    """Remove None e listas vazias, preservando o restante.

    Cópia para salvamento: os dados em memória continuam com
    o esquema completo."""
    if isinstance(valor, dict):
        return {chave: esparsar(item) for chave, item in valor.items()
                if item is not None and item != []}
    if isinstance(valor, list):
        return [esparsar(item) for item in valor]
    return valor


# Salvando dados no JSON da biblioteca
def salvar_modificacoes(arquivo=biblioteca):
    """Salva as modificações de 'dados' no arquivo da biblioteca.

    Utiliza um arquivo temporário para salvamento a prova de interrupções"""
    tmp = arquivo.with_suffix(".json.tmp")  # Cria o endereço do arquivo em memória
    # e substitui '.json' por '.json.tmp'
    salvou = False
    try:
        with open(tmp, "w") as f:  # Cria o arquivo temporário
            json.dump(esparsar(dados), f,
                      ensure_ascii=False, indent=2)
        os.replace(tmp, arquivo)  # mv. Sem brechas para corrupção.
        print(f"Inserções salvas com sucesso em: {biblioteca.resolve()}")
        salvou = True
    except (OSError, TypeError) as e:
        print(f"Ocorreu um erro durante o salvamento no arquivo: {biblioteca.resolve()}:\n\n{e}")
    except Exception as e:
        print(f"Ocorreu um erro:\n\n{e}")
    tmp.unlink(missing_ok=True)  # Caso o replace (mv) funcione, não resta arquivo para remover (rm).
    # Mas caso falhe, é necessário. Por isso utiliza-se o 'missing_ok=True'.
    return salvou
