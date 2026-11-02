"""Sem o data room (ex.: no CI do GitHub, onde os dados brutos não ficam), os testes que leem dados são pulados."""
import pytest

from vitaliza import io


def pytest_collection_modifyitems(config, items):
    if io.DATA.exists():
        return
    pular = pytest.mark.skip(reason="data room ausente (dados brutos fora do repositório)")
    for item in items:
        if "sem_dados" not in item.keywords:
            item.add_marker(pular)
