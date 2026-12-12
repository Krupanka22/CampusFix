from drf_spectacular.utils import extend_schema, OpenApiTypes


def endpoint(description):
    return extend_schema(
        description=description,
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
