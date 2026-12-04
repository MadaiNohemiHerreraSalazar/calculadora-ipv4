# Calculadora de Sub-redes IPv4 (TINF - Trabalho T4)

Aplicação web desenvolvida em Python (Flask) para cálculo de endereçamento e sub-redes IPv4 utilizando exclusivamente manipulação bit a bit (`bitwise`), sem bibliotecas externas de rede.

## Como funciona a lógica Bit a Bit

1. **Representação em 32 bits:** Cada octeto decimal (`0` a `255`) é deslocado para sua posição correspondente (`<< 24`, `<< 16`, `<< 8`, `<< 0`) e unido via `OR` (`|`), formando um inteiro de 32 bits.
2. **Validação de Bits Contíguos na Máscara:** Inverte-se a máscara (`inv = ~mask & 0xFFFFFFFF`). Se os bits `1` forem contíguos à esquerda, os bits `1` do inverso estarão contíguos à direita. Somar `1` ao inverso gera uma potência de 2, satisfazendo a condição `(inv & (inv + 1)) == 0`.
3. **Endereço de Rede:** Operação `IP & Máscara` (zera os bits da porção de host).
4. **Endereço de Broadcast:** Operação `Rede | (~Máscara & 0xFFFFFFFF)` (preenche com `1` todos os bits da porção de host).
5. **Quantidade de Hosts e Exceções CIDR:**
   - Padrão (`/0` a `/30`): $2^{(32 - \text{prefixo})} - 2$ (descontando rede e broadcast).
   - Exceção `/31` (RFC 3021): Enlace ponto a ponto com 2 hosts utilizáveis, sem endereço de rede ou broadcast.
   - Exceção `/32`: Host único (1 endereço), sem rede ou broadcast.

---

## Executando via Docker Hub (Imagem Pública)

Certifique-se de ter o Docker instalado e execute:

```bash
docker run -d -p 5000:5000 --name calculadora-ipv4 seuusuario/calculadora-ipv4:latest