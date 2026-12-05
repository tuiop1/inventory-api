def test_get_products(client, db_tables):
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert response.get_json() == []


def test_get_products_filters_by_name(client, existing_product):
    response = client.get("/api/v1/products", query_string={"name": "REN"})

    assert response.status_code == 200
    assert response.get_json() == [existing_product]
    assert client.get("/api/v1/products", query_string={"name": "Hammer"}).get_json() == []
