"""Persistência das contas, sessões e conversas."""

from __future__ import annotations

import os

from tjsp_cjsg.dominio.gateway.repositorio import Store

__all__ = ["DynamoStore", "MemoryStore", "Store", "get_store", "set_store"]


class MemoryStore:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, str], dict] = {}

    def put(self, item: dict, *, if_absent: bool = False) -> bool:
        key = (item["pk"], item["sk"])
        if if_absent and key in self.rows:
            return False
        self.rows[key] = dict(item)
        return True

    def get(self, pk: str, sk: str) -> dict | None:
        row = self.rows.get((pk, sk))
        return dict(row) if row else None

    def query_pk(self, pk: str, sk_begins: str | None = None) -> list[dict]:
        found = []
        for (row_pk, row_sk), item in self.rows.items():
            if row_pk == pk and (sk_begins is None or row_sk.startswith(sk_begins)):
                found.append(dict(item))
        return found

    def delete(self, pk: str, sk: str) -> None:
        self.rows.pop((pk, sk), None)

    def somar(self, pk: str, sk: str, campo: str, quanto: int = 1, *, ttl: int | None = None) -> None:
        item = self.rows.setdefault((pk, sk), {"pk": pk, "sk": sk})
        item[campo] = int(item.get(campo) or 0) + quanto
        if ttl is not None:
            item["ttl"] = ttl

    def varrer(self, sk_begins: str) -> list[dict]:
        return [dict(item) for (_, row_sk), item in self.rows.items() if row_sk.startswith(sk_begins)]


class DynamoStore:
    def __init__(self, table_name: str) -> None:
        import boto3

        self._table = boto3.resource("dynamodb").Table(table_name)

    def put(self, item: dict, *, if_absent: bool = False) -> bool:
        from botocore.exceptions import ClientError

        kwargs: dict = {"Item": item}
        if if_absent:
            kwargs["ConditionExpression"] = "attribute_not_exists(pk)"
        try:
            self._table.put_item(**kwargs)
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise
        return True

    def get(self, pk: str, sk: str) -> dict | None:
        response = self._table.get_item(Key={"pk": pk, "sk": sk})
        return response.get("Item")

    def query_pk(self, pk: str, sk_begins: str | None = None) -> list[dict]:
        values = {":pk": pk}
        expression = "pk = :pk"
        if sk_begins is not None:
            expression += " AND begins_with(sk, :sk)"
            values[":sk"] = sk_begins
        response = self._table.query(
            KeyConditionExpression=expression,
            ExpressionAttributeValues=values,
        )
        return list(response.get("Items", []))

    def delete(self, pk: str, sk: str) -> None:
        self._table.delete_item(Key={"pk": pk, "sk": sk})

    def somar(self, pk: str, sk: str, campo: str, quanto: int = 1, *, ttl: int | None = None) -> None:
        expressao = "ADD #c :q"
        nomes = {"#c": campo}
        valores: dict = {":q": quanto}
        if ttl is not None:
            expressao += " SET #t = :t"
            nomes["#t"] = "ttl"
            valores[":t"] = ttl
        self._table.update_item(
            Key={"pk": pk, "sk": sk},
            UpdateExpression=expressao,
            ExpressionAttributeNames=nomes,
            ExpressionAttributeValues=valores,
        )

    def varrer(self, sk_begins: str) -> list[dict]:
        """Lê a tabela inteira atrás de um tipo de item. Serve ao painel, que roda pouco."""
        argumentos: dict = {
            "FilterExpression": "begins_with(sk, :sk)",
            "ExpressionAttributeValues": {":sk": sk_begins},
        }
        achados: list[dict] = []
        while True:
            resposta = self._table.scan(**argumentos)
            achados.extend(resposta.get("Items", []))
            if "LastEvaluatedKey" not in resposta:
                return achados
            argumentos["ExclusiveStartKey"] = resposta["LastEvaluatedKey"]


_store: Store | None = None


def get_store() -> Store:
    global _store
    if _store is None:
        _store = DynamoStore(os.environ["TABLE_NAME"])
    return _store


def set_store(store: Store | None) -> None:
    global _store
    _store = store
