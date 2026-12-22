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
def carregar_configuracoes(arquivo = configuracoes_arquivo):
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
def carregar(arquivo = biblioteca):
    """Carrega o arquivo da biblioteca do Mago.

    Self-contained com error handling e sys.exit. Termina o programa em qualquer erro."""
    try:
        with open(arquivo, "r") as f:
            dados_carregados = json.load(f)
        print(f"Biblioteca carregada com sucesso a partir de "
              f"{arquivo.resolve()}.\n")
        return dados_carregados
    except (OSError) as e:
        sys.exit(f"Ocorreu um erro durante o carregamento do arquivo: {arquivo.resolve()}:\n\n{e}")
    except json.JSONDecodeError as e:
        sys.exit(f"{arquivo.resolve()} corrompido na linha {e.lineno}: {e.msg}")
    except Exception as e:
        sys.exit(f"Ocorreu um erro:\n\n{e}")

# Definindo a função de criação de snapshots
def criar_snapshot(dados_entrada, historico_snapshots, limite = 10):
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
def carregar_snapshot(dados_atuais, menu = "n", i = 0):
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
                cancelamento = True # Interpretando inputs vazios como tentativa de saída
                break
            break
        elif menu == "n":
            break
        else:
            print("Resposta inválida.")
    try:
        if cancelamento == False:
            dados_atuais[:] = deepcopy(snapshots[i]) # Sem o slicing, é interpretado como variável local nesse caso
            print(f"Snapshot {i} carregado com sucesso.")
            criar_snapshot(dados, snapshots)         # Atualiza a lista de snapshots. Cria duplicidade,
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
    for d in dados[-1: -6: -1]: # 5 últimos itens, do mais novo para o mais antigo.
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
            continue # Id não faz parte da exibição para o usuário
        if valor is None or valor == []:
            continue # Para evitar impressões de valores não registrados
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
def pesquisar_entrada(nome="", autor="", id="", tags=(),
                      entradas=None):
    """Retorna as entradas que atendem a todos os critérios dados.

    Parâmetros:
        entradas: lista de dicionários, um por entrada, no
            formato usado na biblioteca (chaves como "id",
            "nome", "autor" e "tags"). Se for omitida ou
            None, a pesquisa usa a lista global `dados`;
            uma lista vazia retorna [].
        nome, autor, id, tags: critérios opcionais. Critério
            vazio não filtra; chave ausente numa entrada é
            tratada como valor vazio. `tags` aceita uma tag
            em texto ou uma coleção de tags.

    Nome, autor, id e tags são comparados sem caixa e sem
    espaços nas pontas; com várias tags, a entrada precisa
    contê-las todas. O retorno é uma lista nova com
    referências aos dicionários encontrados."""
    if entradas is None:
        entradas = dados
    if isinstance(tags, str):
        tags = (tags,) if tags else ()
    nome_chave = str(nome).strip().casefold()
    autor_chave = str(autor).strip().casefold()
    id_chave = str(id).strip().casefold()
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
        tags.append(tag) # Adiciona uma tag por vez na lista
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
    insercao = {"id": str(uuid.uuid7()), "nome": nome, "autor": autor}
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
        if confirmacao_insercao in ("s", "y"): # or não é aplicável - criaria um truthy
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
    alvos = []        # Lista de critérios de pesquisa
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
    encontrado = []     # Lista de dicionários
    nao_encontrado = [] # Lista comum
    pulados = []        # Nomes encontrados, mas não selecionados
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
    cont_remocoes = 0 # Contagem de livros removidos
    if len(encontrado) > 0:    # Pelo menos um encontrado
        print("Foram encontrados os livros:")
        for e_livro in encontrado:
            print(f'- {e_livro["autor"]} - {e_livro["nome"]} '
                  f'(registrado em {data_de_registro(e_livro)})')
    if len(nao_encontrado) > 0 : # Pelo menos um não encontrado
        print("\nNÃO foram encontrados os livros:")
        for ne_livro in nao_encontrado: # Utiliza o nome com a capitalização do usuário
            print(f"- {ne_livro}")
    if len(pulados) > 0: # Encontrados, mas não selecionados
        print("\nEntradas encontradas, mas não selecionadas:")
        for p_livro in pulados:
            print(f"- {p_livro}")
    if len(encontrado) == 0:     # Nenhum selecionado, fim de operação
        print("Nenhuma entrada selecionada para remoção. "
              "Operação encerrada.")
        return

    # Confirmação e remoção dos alvos encontrados
    while True:
        seguir = input("Deseja prosseguir com a remoção dos livros encontrados (s/n)?")
        if seguir in("s", "y"):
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
        else: # Cobre o caso de respostas vazias; como em um enter acidental
            print("Resposta inválida.")

    # Mensagens finais e criação de snapshot automático
    if len(alvos) == 1:  # Em caso de remoção única
        print(f"\nO processo de remoção foi concluído e "
              f"{cont_remocoes} de {len(alvos)} livro foi removido.\n")
    elif len(alvos) > 1: # Em caso de diversos alvos
        print(f"\nO processo de remoção foi concluído e "
              f"{cont_remocoes} de {len(alvos)} livros foram removidos.\n")
    criar_snapshot(dados, snapshots) # Snapshot criado após as modificações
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
def salvar_modificacoes(arquivo = biblioteca):
    """Salva as modificações de 'dados' no arquivo da biblioteca.

    Utiliza um arquivo temporário para salvamento a prova de interrupções"""
    tmp = arquivo.with_suffix(".json.tmp")                    # Cria o endereço do arquivo em memória
                                                              # e substitui '.json' por '.json.tmp'
    try:
        with open(tmp, "w") as f:                             # Cria o arquivo temporário
            json.dump(esparsar(dados), f,
                      ensure_ascii=False, indent=2)
        os.replace(tmp, arquivo)                              # mv. Sem brechas para corrupção.
        print(f"Inserções salvas com sucesso em: {biblioteca.resolve()}")
    except (OSError, TypeError) as e:
        print(f"Ocorreu um erro durante o salvamento no arquivo: {biblioteca.resolve()}:\n\n{e}")
    except Exception as e:
        print(f"Ocorreu um erro:\n\n{e}")
    tmp.unlink(missing_ok=True) # Caso o replace (mv) funcione, não resta arquivo para remover (rm).
                                # Mas caso falhe, é necessário. Por isso utiliza-se o 'missing_ok=True'.
