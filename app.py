from flask import Flask, render_template, request, jsonify

app = Flask(__name__)


def validar_e_converter_ip(ip_str: str) -> int:
    """
    Valida uma string IPv4 (ex: '172.16.45.200') e a converte manualmente
    para um número inteiro sem sinal de 32 bits usando deslocamento de bits.
    """
    if not ip_str or not isinstance(ip_str, str):
        raise ValueError("O endereço IP não pode estar vazio.")

    partes = ip_str.strip().split(".")
    if len(partes) != 4:
        raise ValueError(f"Formato de IP inválido ('{ip_str}'). Deve conter exatamente 4 octetos.")

    ip_int = 0
    for parte in partes:
        # Impede sinais (+ ou -), espaços ou strings não numéricas
        if not parte.isdigit():
            raise ValueError(f"Octeto inválido ('{parte}') no endereço IP.")
        # Impede zeros à esquerda ambíguos (ex: '010'), exceto o próprio '0'
        if len(parte) > 1 and parte.startswith("0"):
            raise ValueError(f"Octeto com zero à esquerda não permitido ('{parte}').")

        octeto = int(parte)
        if octeto < 0 or octeto > 255:
            raise ValueError(f"Octeto fora do intervalo 0-255 ('{octeto}').")

        # Desloca os bits existentes 8 posições à esquerda e insere o novo octeto via OR
        ip_int = (ip_int << 8) | octeto

    return ip_int


def validar_e_converter_mascara(mask_str: str) -> tuple[int, int]:
    """
    Valida a máscara (em formato '/20', '20' ou '255.255.240.0') e verifica
    se os bits '1' são estritamente contíguos da esquerda para a direita.
    Retorna uma tupla: (mascara_32bits, prefixo_cidr).
    """
    if not mask_str or not isinstance(mask_str, str):
        raise ValueError("A máscara de rede não pode estar vazia.")

    mask_str = mask_str.strip()

    # Caso 1: Notação CIDR (ex: '/20' ou '20')
    if mask_str.startswith("/") or ("." not in mask_str):
        prefixo_str = mask_str[1:] if mask_str.startswith("/") else mask_str
        if not prefixo_str.isdigit():
            raise ValueError(f"Prefixo CIDR inválido ('{mask_str}').")

        prefixo = int(prefixo_str)
        if prefixo < 0 or prefixo > 32:
            raise ValueError(f"Prefixo fora do intervalo permitido de 0 a 32 ('/{prefixo}').")

        # Gera 32 bits com 'prefixo' bits 1 à esquerda e (32 - prefixo) bits 0 à direita
        mask_int = (0xFFFFFFFF << (32 - prefixo)) & 0xFFFFFFFF if prefixo > 0 else 0
        return mask_int, prefixo

    # Caso 2: Notação decimal pontuada (ex: '255.255.240.0')
    mask_int = validar_e_converter_ip(mask_str)

    # Verifica se os bits 1 são contíguos:
    # Ao inverter a máscara (~mask_int & 0xFFFFFFFF), todos os bits de host viram 1 à direita.
    # Somando 1 ao inverso, o resultado deve ser uma potência de 2 (apenas um bit 1).
    # Logo, inv & (inv + 1) deve ser obrigatoriamente igual a 0.
    inverso = (~mask_int) & 0xFFFFFFFF
    if (inverso & (inverso + 1)) != 0:
        raise ValueError(f"Máscara inválida ('{mask_str}'): os bits 1 não são contíguos.")

    # Conta quantos bits 1 existem na máscara para determinar o prefixo
    prefixo = 0
    temp = mask_int
    while temp & 0x80000000:
        prefixo += 1
        temp = (temp << 1) & 0xFFFFFFFF

    return mask_int, prefixo


def int_para_decimal(valor_32bits: int) -> str:
    """Converte um inteiro de 32 bits para notação decimal pontuada (A.B.C.D)."""
    o1 = (valor_32bits >> 24) & 0xFF
    o2 = (valor_32bits >> 16) & 0xFF
    o3 = (valor_32bits >> 8) & 0xFF
    o4 = valor_32bits & 0xFF
    return f"{o1}.{o2}.{o3}.{o4}"


def int_para_binario_pontuado(valor_32bits: int) -> str:
    """Converte um inteiro de 32 bits para 4 octetos binários separados por ponto."""
    octetos_bin = []
    for deslocamento in (24, 16, 8, 0):
        octeto = (valor_32bits >> deslocamento) & 0xFF
        octetos_bin.append(format(octeto, "08b"))
    return ".".join(octetos_bin)


def calcular_subrede(ip_str: str, mask_str: str) -> dict:
    """Executa todos os cálculos de sub-rede utilizando operações bit a bit."""
    ip_int = validar_e_converter_ip(ip_str)
    mask_int, prefixo = validar_e_converter_mascara(mask_str)

    # Máscara curinga (wildcard): inverso bit a bit da máscara de rede
    wildcard_int = (~mask_int) & 0xFFFFFFFF

    # Endereço de rede: IP AND Máscara
    rede_int = ip_int & mask_int

    # Endereço de broadcast: Rede OR Wildcard
    broadcast_int = rede_int | wildcard_int

    # Tratamento das regras e exceções CIDR (/31 e /32)
    if prefixo == 32:
        # Host único: não há endereço de rede nem broadcast
        rede_str = "não há"
        broadcast_str = "não há"
        total_hosts = 1
        faixa_hosts = int_para_decimal(ip_int)
    elif prefixo == 31:
        # RFC 3021 (enlace ponto a ponto): 2 hosts utilizáveis, sem rede/broadcast
        rede_str = "não há"
        broadcast_str = "não há"
        total_hosts = 2
        faixa_hosts = f"{int_para_decimal(rede_int)} a {int_para_decimal(broadcast_int)}"
    else:
        # Cálculo padrão para prefixos de /0 a /30
        rede_str = int_para_decimal(rede_int)
        broadcast_str = int_para_decimal(broadcast_int)
        bits_host = 32 - prefixo
        total_hosts = (1 << bits_host) - 2  # Equivalente a (2 ^ bits_host) - 2
        primeiro_host = int_para_decimal(rede_int + 1)
        ultimo_host = int_para_decimal(broadcast_int - 1)
        faixa_hosts = f"{primeiro_host} a {ultimo_host}"

    return {
        "ip_binario": int_para_binario_pontuado(ip_int),
        "mascara_prefixo": f"/{prefixo}",
        "mascara_decimal": int_para_decimal(mask_int),
        "mascara_binario": int_para_binario_pontuado(mask_int),
        "endereco_rede": rede_str,
        "endereco_broadcast": broadcast_str,
        "quantidade_hosts": total_hosts,
        "faixa_hosts": faixa_hosts,
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/calcular", methods=["POST"])
def api_calcular():
    dados = request.get_json(silent=True) or {}
    ip_input = dados.get("ip", "")
    mask_input = dados.get("mascara", "")

    try:
        resultado = calcular_subrede(ip_input, mask_input)
        return jsonify({"sucesso": True, "dados": resultado}), 200
    except ValueError as erro:
        # Retorna erro tratado sem derrubar a aplicação
        return jsonify({"sucesso": False, "erro": str(erro)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)