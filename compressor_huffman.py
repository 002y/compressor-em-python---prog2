"""
Compressor de texto usando Codificação de Huffman.
Feito do zero: sem bibliotecas de compressão e sem classes
(só funções, listas e dicionários).

Uso:
    python compressor_huffman.py comprimir   entrada.txt saida.huff
    python compressor_huffman.py descomprimir saida.huff recuperado.txt

Formato do arquivo comprimido:
    4 bytes  -> tamanho original (em bytes)
    2 bytes  -> quantidade de símbolos distintos
    N x 5    -> (1 byte do símbolo + 4 bytes da frequência)
    resto    -> bits dos códigos de Huffman, com padding no último byte
"""

import sys


def criar_no(simbolo, freq, esq=None, dir=None):
    """Um nó da árvore é um dicionário."""
    return {"simbolo": simbolo, "freq": freq, "esq": esq, "dir": dir}


def eh_folha(no):
    return no["esq"] is None and no["dir"] is None


def contar_frequencias(dados):
    freq = {}
    for byte in dados:
        freq[byte] = freq.get(byte, 0) + 1
    return freq


def construir_arvore(freq):
    """Junta repetidamente os dois nós de menor frequência."""
    fila = []
    for simbolo in sorted(freq):
        fila.append(criar_no(simbolo, freq[simbolo]))

    while len(fila) > 1:
        fila.sort(key=lambda no: no["freq"])  # sort estável -> resultado determinístico
        a = fila.pop(0)
        b = fila.pop(0)
        fila.append(criar_no(None, a["freq"] + b["freq"], a, b))

    if len(fila) == 0:
        return None
    return fila[0]


def gerar_codigos(no, prefixo, tabela):
    """Percorre a árvore: esquerda = '0', direita = '1'."""
    if no is None:
        return
    if eh_folha(no):
        if prefixo == "":
            prefixo = "0"  # caso de um único símbolo
        tabela[no["simbolo"]] = prefixo
        return
    gerar_codigos(no["esq"], prefixo + "0", tabela)
    gerar_codigos(no["dir"], prefixo + "1", tabela)


def comprimir(dados):
    freq = contar_frequencias(dados)

    cabecalho = len(dados).to_bytes(4, "big") + len(freq).to_bytes(2, "big")
    for simbolo in sorted(freq):
        cabecalho += bytes([simbolo]) + freq[simbolo].to_bytes(4, "big")

    if len(dados) == 0:
        return cabecalho

    raiz = construir_arvore(freq)
    tabela = {}
    gerar_codigos(raiz, "", tabela)

    bits = ""
    for byte in dados:
        bits += tabela[byte]
    bits += "0" * ((8 - len(bits) % 8) % 8)  # padding até completar bytes

    corpo = bytearray()
    for i in range(0, len(bits), 8):
        corpo.append(int(bits[i:i + 8], 2))

    return cabecalho + bytes(corpo)


def descomprimir(conteudo):
    tamanho = int.from_bytes(conteudo[0:4], "big")
    n_simbolos = int.from_bytes(conteudo[4:6], "big")
    if tamanho == 0:
        return b""

    freq = {}
    pos = 6
    for _ in range(n_simbolos):
        simbolo = conteudo[pos]
        freq[simbolo] = int.from_bytes(conteudo[pos + 1:pos + 5], "big")
        pos += 5

    raiz = construir_arvore(freq)

    # Caso especial: arquivo com um único tipo de caractere
    if eh_folha(raiz):
        return bytes([raiz["simbolo"]]) * tamanho

    saida = bytearray()
    no = raiz
    for byte in conteudo[pos:]:
        for i in range(7, -1, -1):
            bit = (byte >> i) & 1
            if bit == 1:
                no = no["dir"]
            else:
                no = no["esq"]
            if eh_folha(no):
                saida.append(no["simbolo"])
                no = raiz
                if len(saida) == tamanho:
                    return bytes(saida)
    return bytes(saida)


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("comprimir", "descomprimir"):
        print(__doc__)
        sys.exit(1)

    modo = sys.argv[1]
    entrada = sys.argv[2]
    saida = sys.argv[3]

    with open(entrada, "rb") as f:
        dados = f.read()

    if modo == "comprimir":
        resultado = comprimir(dados)
    else:
        resultado = descomprimir(dados)

    with open(saida, "wb") as f:
        f.write(resultado)

    if modo == "comprimir":
        antes = len(dados)
        depois = len(resultado)
        taxa = (1 - depois / antes) * 100 if antes else 0
        print(f"Original: {antes} bytes | Comprimido: {depois} bytes | Redução: {taxa:.1f}%")
    else:
        print(f"Arquivo restaurado em '{saida}' ({len(resultado)} bytes)")


if __name__ == "__main__":
    main()
