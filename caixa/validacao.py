"""Conversão e validação dos dados recebidos pela API.

Todas as funções levantam ``ErroValidacao`` com uma mensagem pronta para ser
mostrada ao usuário quando o dado é inválido.
"""

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

# Teto de sanidade: R$ 10 bilhões. Evita estouro de inteiro e valores absurdos.
MAX_CENTAVOS = 10**12

TAMANHO_MAX_DESCRICAO = 200
TAMANHO_MAX_CATEGORIA = 60

_RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_RE_MES = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ErroValidacao(ValueError):
    pass


def para_centavos(valor, *, permitir_zero_ou_negativo=False, campo="valor"):
    """Converte um valor em reais (número ou texto, aceita vírgula) para
    centavos inteiros, arredondando para 2 casas decimais."""
    if isinstance(valor, bool) or valor is None:
        raise ErroValidacao(f"{campo} inválido")
    try:
        dec = Decimal(str(valor).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ErroValidacao(f"{campo} inválido") from None

    if not dec.is_finite():
        raise ErroValidacao(f"{campo} inválido")

    centavos = int((dec * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    if abs(centavos) > MAX_CENTAVOS:
        raise ErroValidacao(f"{campo} muito alto")
    if not permitir_zero_ou_negativo and centavos <= 0:
        raise ErroValidacao(f"{campo} deve ser maior que zero")
    return centavos


def para_reais(centavos):
    """Converte centavos inteiros para reais (float) para a resposta JSON."""
    return round((centavos or 0) / 100, 2)


def data_iso(valor, campo="data"):
    """Valida uma data no formato AAAA-MM-DD e a devolve normalizada."""
    if not isinstance(valor, str) or not _RE_DATA.match(valor.strip()):
        raise ErroValidacao(f"{campo} inválida (use AAAA-MM-DD)")
    try:
        return date.fromisoformat(valor.strip()).isoformat()
    except ValueError:
        raise ErroValidacao(f"{campo} inválida (use AAAA-MM-DD)") from None


def mes_iso(valor, campo="mes"):
    """Valida um mês no formato AAAA-MM."""
    if not isinstance(valor, str) or not _RE_MES.match(valor.strip()):
        raise ErroValidacao(f"{campo} inválido (use AAAA-MM)")
    return valor.strip()


def texto(valor, campo, *, obrigatorio, tamanho_max):
    """Valida um campo de texto, removendo espaços nas pontas."""
    if valor is None:
        valor = ""
    if not isinstance(valor, str):
        raise ErroValidacao(f"{campo} deve ser texto")
    valor = valor.strip()
    if obrigatorio and not valor:
        raise ErroValidacao(f"Campo obrigatório faltando: {campo}")
    if len(valor) > tamanho_max:
        raise ErroValidacao(f"{campo} muito longo (máximo {tamanho_max} caracteres)")
    return valor
