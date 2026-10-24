"""Fachada das cortes. O cadastro é uma entidade de domínio."""

from tjsp_cjsg.dominio.entidade.corte import (
    ESAJ,
    OUTRAS,
    TRT15,
    codigo_tribunal,
    nome_tribunal,
    tribunais_aceitos,
)

__all__ = ["ESAJ", "OUTRAS", "TRT15", "codigo_tribunal", "nome_tribunal", "tribunais_aceitos"]
