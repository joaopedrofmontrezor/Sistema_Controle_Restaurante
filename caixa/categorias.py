"""Categorias operacionais exibidas na interface.

Fonte única: o formulário de lançamento e o filtro do histórico são gerados
a partir destas listas. Cada item é (valor gravado no banco, rótulo exibido).

Atenção: o *valor* é o que fica gravado nos lançamentos. Alterar um valor
existente faz os lançamentos antigos deixarem de bater com o filtro.
"""

CATEGORIAS_ENTRADA = [
    ("Vendas", "Vendas Balcão / Salão"),
    ("Delivery", "Delivery / iFood / WhatsApp"),
    ("Outros recebimentos", "Outros Recebimentos"),
]

CATEGORIAS_SAIDA = [
    ("Fornecedores", "Fornecedores / Compras de Insumos"),
    ("Salários", "Salários / Vale Funcionários"),
    ("Contas fixas", "Contas Fixas (Água, Luz, Aluguel)"),
    ("Manutenção", "Manutenção & Equipamentos"),
    ("Outras despesas", "Outras Despesas Operacionais"),
]
