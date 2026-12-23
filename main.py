#!/usr/bin/env python3

import json
import os
import sys
import uuid
from copy import deepcopy
from datetime import date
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

    Cada chave é conferida por si: valor inválido ou ausente
    recebe o padrão daquela chave, sem afetar as demais, e
    chave desconhecida é ignorada. O retorno sempre traz as
    cinco chaves: `fonte_de_dados` (nome de arquivo simples
    dentro de `dados/`), `limite_snapshots` (inteiro >= 1,
    sem booleanos) e `salvar_ao_inserir`/`salvar_ao_editar`/
    `salvar_ao_remover` (booleanos)."""
    padrao = {"fonte_de_dados": "dados.json",
              "limite_snapshots": 15,
              "salvar_ao_inserir": False,
              "salvar_ao_editar": False,
              "salvar_ao_remover": False}
    try:
        with open(arquivo, "r") as f:
            config = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Configurações não lidas ({e}).\n"
              f"Usando arquivo de dados padrão: "
              f"{padrao['fonte_de_dados']}")
        return dict(padrao)
    if not isinstance(config, dict):
        return dict(padrao)
    resultado = dict(padrao)
    nome = config.get("fonte_de_dados")
    if (isinstance(nome, str) and nome.strip()
            and Path(nome).name == nome):
        resultado["fonte_de_dados"] = nome
    limite = config.get("limite_snapshots")
    if (isinstance(limite, int) and not isinstance(limite, bool)
            and limite >= 1):
        resultado["limite_snapshots"] = limite
    for chave in ("salvar_ao_inserir", "salvar_ao_editar",
                  "salvar_ao_remover"):
        if isinstance(config.get(chave), bool):
            resultado[chave] = config[chave]
    return resultado


# Definindo o arquivo de dados a partir das configurações
configuracoes = carregar_configuracoes()
biblioteca = pasta_dados / configuracoes["fonte_de_dados"]
# Valores capturados uma única vez, na carga: editar o arquivo
# ou o dicionário depois não altera o comportamento do
# processo; mudança de configuração exige reiniciar.
limite_snapshots = configuracoes["limite_snapshots"]
salvar_ao_inserir = configuracoes["salvar_ao_inserir"]
salvar_ao_editar = configuracoes["salvar_ao_editar"]
salvar_ao_remover = configuracoes["salvar_ao_remover"]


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
def criar_snapshot(dados_entrada, historico_snapshots):
    """Guarda até `limite_snapshots` snapshots, sob demanda.

    O limite vem da configuração capturada na carga.
    Automaticamente apaga os mais antigos com `pop(0)`
    enquanto a lista superar o limite."""
    snapshot_removido = False
    historico_snapshots.append(deepcopy(dados_entrada))
    while len(historico_snapshots) > limite_snapshots:
        historico_snapshots.pop(0)
        snapshot_removido = True
    if snapshot_removido:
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


# Definindo a função de localização de entradas pelo id
def _encontrar_ocorrencias_por_id(id_buscado, entradas):
    """Retorna [(índice, entrada), ...] com o id dado.

    Compara ignorando caixa e espaços nas pontas, como a
    pesquisa; entradas que não são dicionários são
    ignoradas. Lista vazia quando nada corresponde.
    Quem chama valida texto não vazio antes."""
    chave = str(id_buscado).strip().casefold()
    return [(i, e) for i, e in enumerate(entradas)
            if isinstance(e, dict)
            and str(e.get("id", "")).casefold() == chave]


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


# Definindo a função de salvamento após uma modificação
def _tentar_salvar(deve_salvar, rotulo, erros):
    """Salva quando a configuração da operação manda salvar.

    Retorna True somente se salvou. Com `deve_salvar` falso,
    nem tenta e retorna False sem erro. Se tentar e
    `salvar_modificacoes()` devolver False, acrescenta a
    falha a `erros`; a modificação permanece em memória."""
    if not deve_salvar:
        return False
    salvou = salvar_modificacoes()
    if not salvou:
        erros.append(f"{rotulo} aplicada em memória, mas o "
                     f"salvamento no arquivo falhou")
    return salvou


# Definindo a função de edição de uma entrada por patch
def editar_entrada(id_buscado, alteracoes, permitir_duplicata=False):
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
    A verificação ocorre mesmo quando permitido, e os
    ids conflitantes são sempre devolvidos no retorno.

    O salvamento automático segue `salvar_ao_editar`,
    capturado na carga; só reiniciando o programa para
    mudá-lo. Se configurado e o salvamento falhar, a
    edição permanece aplicada em memória.

    Retorno: {"aplicado_em_memoria", "salvo_no_arquivo",
    "id_da_entrada", "entrada_resultante",
    "mensagens_de_erro", "ids_das_entradas_duplicadas"}.
    "aplicado_em_memoria" indica aplicação em `dados`;
    "salvo_no_arquivo" indica persistência efetiva nesta
    operação. "entrada_resultante" é a cópia esparsa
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
    encontradas = _encontrar_ocorrencias_por_id(id_buscado, dados)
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
    if not erros:
        par_atual = (str(atual.get("nome", "")).strip().casefold(),
                     str(atual.get("autor", "")).strip().casefold())
        par_novo = (str(copia.get("nome", "")).strip().casefold(),
                    str(copia.get("autor", "")).strip().casefold())
        if par_novo != par_atual:
            duplicatas = [e for e in encontrar_duplicatas(copia, dados)
                          if e is not atual]
            if duplicatas and not permitir_duplicata:
                erros.append("A edição criaria uma entrada duplicada "
                             "(mesmo nome e autor de outra entrada)")
    if erros:
        return resposta(False, deepcopy(atual), erros,
                        [e.get("id") for e in duplicatas])
    dados[indice] = copia
    criar_snapshot(dados, snapshots)
    salvou_no_arquivo = _tentar_salvar(salvar_ao_editar,
                                       "Edição", erros)
    return resposta(True, deepcopy(copia), erros,
                    [e.get("id") for e in duplicatas],
                    salvo_no_arquivo=salvou_no_arquivo)


# Definindo a função de inserção de uma entrada, sem interação
def inserir_entrada(entrada, permitir_duplicata=False):
    """Insere uma entrada nova em `dados`, sem interação.

    Parâmetros:
        entrada: dicionário com a entrada a criar, no mesmo
            esquema do arquivo de dados. ``nome`` e
            ``autor`` são obrigatórios (textos não vazios).
            ``tags`` é opcional: ausente ou None significa
            nenhuma tag; texto único vale como lista de
            uma tag, e valem as mesmas formas da edição,
            aplicadas sobre a lista vazia (itens repetidos
            são eliminados, ignorando caixa e espaços nas
            pontas). ``leituras`` é opcional: ausente ou
            None significa nenhuma leitura; quando presente,
            deve ser uma lista de objetos completos, cada
            um com ``inicio``/``fim`` opcionais (texto
            AAAA-MM-DD, None ou ausente) e ``pausas``
            opcional, lista de objetos com ``interrompido``
            obrigatório e ``retornado`` opcional, nas
            mesmas condições. Pode haver leitura nova
            mesmo sem a anterior ter ``fim``; a ordem
            cronológica entre os fatos continua conferida
            na validação. ``id`` não pode ser informado:
            é gerado aqui, como UUIDv7. Campo desconhecido
            é erro.
        permitir_duplicata: duplicata é o mesmo
            nome+autor normalizados (sem caixa e sem
            espaços nas pontas) de outra entrada. Ela é
            sempre verificada e sempre reportada em
            ``ids_das_entradas_duplicadas``; com este
            parâmetro falso (padrão), a inserção é
            rejeitada; verdadeiro, ela prossegue mesmo
            com duplicata encontrada.

    O salvamento automático segue `salvar_ao_inserir`,
    capturado na carga; só reiniciando o programa para
    mudá-lo. Desligado (padrão), nada é persistido nesta
    chamada: a persistência é decisão separada de quem
    chama, no mesmo processo, via
    ``salvar_modificacoes()``.

    A entrada recebida não é alterada nem referenciada:
    a candidata é montada sobre cópias, normalizada e
    validada por inteiro (`validar_entrada`); só então é
    acrescentada a `dados`, seguida de um snapshot. Em
    caso de erro, nada muda em `dados` e nenhum snapshot
    é criado.

    Retorno: {"aplicado_em_memoria", "salvo_no_arquivo",
    "id_da_entrada", "entrada_resultante",
    "mensagens_de_erro", "ids_das_entradas_duplicadas"}.
    "id_da_entrada" é o UUIDv7 gerado, ou None em caso de
    erro. "entrada_resultante" é a cópia esparsa da
    entrada inserida — exatamente a forma que o
    salvamento gravaria, sem os campos não informados —
    ou None em caso de erro. "mensagens_de_erro" vem
    vazia no sucesso, salvo falha no salvamento
    configurado, caso em que a inserção permanece
    aplicada em memória."""

    def resposta(aplicado_em_memoria, id_da_entrada, valor,
                 mensagens_de_erro, ids_duplicadas=(),
                 salvo_no_arquivo=False):
        return {"aplicado_em_memoria": aplicado_em_memoria,
                "salvo_no_arquivo": salvo_no_arquivo,
                "id_da_entrada": id_da_entrada,
                "entrada_resultante": esparsar(valor)
                if valor is not None else None,
                "mensagens_de_erro": list(mensagens_de_erro),
                "ids_das_entradas_duplicadas": list(ids_duplicadas)}

    if not isinstance(entrada, dict):
        return resposta(False, None, None,
                        ["Entrada deve ser um objeto (dict)"])
    erros = []
    if "id" in entrada:
        erros.append("id: o identificador é gerado pela "
                     "inserção e não pode ser informado")
    for campo in sorted(set(entrada)
                        - {"nome", "autor", "tags", "leituras",
                           "id"}, key=str):
        erros.append(f"entrada: campo desconhecido: {campo}")
    for campo in ("nome", "autor"):
        valor = entrada.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            erros.append(f"{campo}: texto não vazio obrigatório")
    tags = _aplicar_tags([], entrada.get("tags"), "tags", erros)
    leituras_brutas = entrada.get("leituras")
    if leituras_brutas is None:
        leituras = []
    elif not isinstance(leituras_brutas, list):
        erros.append("leituras: esperado uma lista de leituras")
        leituras = []
    else:
        for i, item in enumerate(leituras_brutas):
            _validar_nova_leitura(item, f"leituras[{i}]", erros)
        leituras = deepcopy(leituras_brutas)
    if erros:
        return resposta(False, None, None, erros)
    candidata = {"id": str(uuid.uuid7()),
                 "nome": entrada["nome"],
                 "autor": entrada["autor"],
                 "tags": tags, "leituras": leituras}
    normalizar_entradas([candidata])
    erros = validar_entrada(candidata)
    duplicatas = (encontrar_duplicatas(candidata, dados)
                  if not erros else [])
    ids_duplicadas = [e.get("id") for e in duplicatas]
    if duplicatas and not permitir_duplicata:
        erros.append("A inserção criaria uma entrada duplicada "
                     "(mesmo nome e autor de outra entrada)")
    if erros:
        return resposta(False, None, None, erros, ids_duplicadas)
    dados.append(candidata)
    criar_snapshot(dados, snapshots)
    salvou_no_arquivo = _tentar_salvar(salvar_ao_inserir,
                                       "Inserção", erros)
    return resposta(True, candidata["id"], deepcopy(candidata),
                    erros, ids_duplicadas,
                    salvo_no_arquivo=salvou_no_arquivo)


# Definindo a função de remoção de uma entrada, sem interação
def remover_entrada(id_buscado):
    """Remove de `dados` a entrada com o id dado, sem interação.

    Quem chama deve antes localizar a entrada pretendida,
    por exemplo com `pesquisar_entrada()`, e informar o
    seu id. A comparação ignora caixa e espaços nas
    pontas, como na edição. Remove uma única entrada por
    chamada; duplicata de nome+autor com outro id não
    impede a remoção, porque o id identifica exatamente
    uma entrada.

    Caso o id seja inválido (não texto ou vazio), não seja
    encontrado ou esteja duplicado na coleção, nada é
    removido e nenhum snapshot é criado. Com id duplicado,
    nenhum dos dois é removido: a operação é recusada com
    os índices das ocorrências na mensagem de erro.

    O salvamento automático segue `salvar_ao_remover`,
    capturado na carga; só reiniciando o programa para
    mudá-lo. Desligado (padrão), nada é persistido nesta
    chamada: a persistência é decisão separada de quem
    chama, no mesmo processo, via
    ``salvar_modificacoes()``.

    Retorno: {"aplicado_em_memoria", "salvo_no_arquivo",
    "id_da_entrada", "entrada_removida",
    "mensagens_de_erro", "ids_das_entradas_duplicadas"}.
    "id_da_entrada" é o id recebido, como informado.
    "entrada_removida" é a cópia esparsa da entrada
    removida — todos os seus fatos, sem os campos não
    informados — independente de `dados`, ou None em caso
    de erro. "ids_das_entradas_duplicadas" é sempre
    lista vazia nesta função, mantida para o retorno ter
    o mesmo formato das demais operações.
    "mensagens_de_erro" vem vazia no sucesso, salvo falha
    de salvamento com a configuração ligada, caso em que
    a remoção permanece aplicada em memória."""

    def resposta(aplicado_em_memoria, valor, mensagens_de_erro,
                 salvo_no_arquivo=False):
        return {"aplicado_em_memoria": aplicado_em_memoria,
                "salvo_no_arquivo": salvo_no_arquivo,
                "id_da_entrada": id_buscado,
                "entrada_removida": esparsar(valor)
                if valor is not None else None,
                "mensagens_de_erro": list(mensagens_de_erro),
                "ids_das_entradas_duplicadas": []}

    if not isinstance(id_buscado, str) or not id_buscado.strip():
        return resposta(False, None,
                        [f"Id inválido para remoção: "
                         f"{id_buscado!r}"])
    encontradas = _encontrar_ocorrencias_por_id(id_buscado, dados)
    if not encontradas:
        return resposta(False, None,
                        [f"Entrada não encontrada para o id: "
                         f"{id_buscado}"])
    if len(encontradas) > 1:
        indices = [i for i, _ in encontradas]
        return resposta(False, None,
                        [f"Id duplicado na coleção nos índices: "
                         f"{indices}"])
    indice, atual = encontradas[0]
    removida = deepcopy(atual)
    dados.pop(indice)
    criar_snapshot(dados, snapshots)
    erros = []
    salvou_no_arquivo = _tentar_salvar(salvar_ao_remover,
                                       "Remoção", erros)
    return resposta(True, removida, erros,
                    salvo_no_arquivo=salvou_no_arquivo)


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
