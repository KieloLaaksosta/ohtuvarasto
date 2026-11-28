"""Tests for the Flask warehouse interface."""

import pytest

from web import create_app


@pytest.fixture
def client():
    """Return a test client with a fresh in-memory warehouse list."""
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def create_warehouse(client, name="Mehu", capacity="10"):
    return client.post(
        "/varastot", data={"nimi": name, "tilavuus": capacity}, follow_redirects=True
    )


def test_home_page_shows_empty_state(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Ei vielä varastoja" in response.get_data(as_text=True)


def test_create_warehouse_and_show_its_capacity(client):
    response = create_warehouse(client, "Omena", "20")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Omena" in page
    assert "20" in page
    assert "0" in page
    assert "Varasto Omena luotiin." in page


@pytest.mark.parametrize(
    ("name", "capacity"),
    [("", "10"), ("   ", "10"), ("Mehu", ""), ("Mehu", "abc"),
     ("Mehu", "0"), ("Mehu", "-1"), ("Mehu", "nan"), ("Mehu", "inf")],
)
def test_invalid_warehouse_is_rejected(client, name, capacity):
    response = create_warehouse(client, name, capacity)
    page = response.get_data(as_text=True)

    assert "Varasto Mehu luotiin." not in page
    assert "Kaikki varastot" in page
    assert "Kapasiteetin pitää olla positiivinen luku." in page or "Anna varastolle nimi." in page


def test_add_and_remove_stock_updates_level(client):
    create_warehouse(client)

    added = client.post("/varastot/1/lisaa", data={"maara": "7"}, follow_redirects=True)
    assert "7</strong>" in added.get_data(as_text=True)
    assert "3</strong>" in added.get_data(as_text=True)

    removed = client.post("/varastot/1/ota", data={"maara": "2"}, follow_redirects=True)
    page = removed.get_data(as_text=True)
    assert page.count("5</strong>") == 2  # Saldo 5 ja vapaata tilaa 5.
    assert "Varastosta Mehu otettiin 2." in page


def test_addition_is_limited_by_capacity_and_removal_by_available_stock(client):
    create_warehouse(client, capacity="10")
    client.post("/varastot/1/lisaa", data={"maara": "15"})
    response = client.post("/varastot/1/ota", data={"maara": "15"}, follow_redirects=True)
    page = response.get_data(as_text=True)

    assert "10</strong>" in page
    assert "0</strong>" in page
    assert "Varastosta Mehu otettiin 10." in page


@pytest.mark.parametrize("amount", ["", "abc", "0", "-2", "nan", "inf"])
def test_invalid_stock_amount_is_rejected(client, amount):
    create_warehouse(client)
    response = client.post(
        "/varastot/1/lisaa", data={"maara": amount}, follow_redirects=True
    )

    assert "Määrän pitää olla positiivinen luku." in response.get_data(as_text=True)


def test_unknown_warehouse_or_operation_returns_not_found(client):
    create_warehouse(client)

    assert client.post("/varastot/2/lisaa", data={"maara": "1"}).status_code == 404
    assert client.post("/varastot/1/poista", data={"maara": "1"}).status_code == 404
