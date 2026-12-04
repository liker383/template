from sqlalchemy import String, cast, or_
from starlette_admin.contrib.sqla.filters import ContainsFilter, SqlaFilterRegistry
from starlette_admin.fields import RelationField
from starlette_admin.filters import filters


def relation_clause(model, name, columns, extra, like):
    rel = getattr(model, name)
    conds = [cast(c, String).ilike(like) for c in columns]
    conds.extend(fn(like) for fn in extra.get(name, ()))
    cond = or_(*conds)
    return rel.any(cond) if rel.property.uselist else rel.has(cond)


class RelationContainsFilter(ContainsFilter):
    def apply(self, ctx):
        view = ctx.view
        return relation_clause(
            view.model,
            ctx.field_name,
            view.relation_columns[ctx.field_name],
            view.relation_extra,
            f"%{ctx.value}%",
        )


class RelationFilterRegistry(SqlaFilterRegistry):
    @filters(RelationField)
    def relation_filters(self, field):
        return [RelationContainsFilter]


class RelationSearchMixin:
    relation_columns = {}
    relation_extra = {}
    search_columns = ()

    def get_filter_registry(self):
        return RelationFilterRegistry()

    def get_search_query(self, request, term: str):
        like = f"%{term}%"
        clauses = [
            relation_clause(self.model, name, columns, self.relation_extra, like)
            for name, columns in self.relation_columns.items()
        ]
        clauses.extend(cast(c, String).ilike(like) for c in self.search_columns)
        return or_(*clauses)
