from insighta_cli.commands.profiles import query_filters


def test_query_filters_maps_country_to_backend_country_id():
    filters = query_filters(
        gender="male",
        country="ng",
        age_group="adult",
        min_age=25,
        max_age=40,
        sort_by="age",
        order="desc",
        page=2,
        limit=20,
    )

    assert filters == {
        "gender": "male",
        "country_id": "NG",
        "age_group": "adult",
        "min_age": 25,
        "max_age": 40,
        "sort_by": "age",
        "order": "desc",
        "page": 2,
        "limit": 20,
    }
