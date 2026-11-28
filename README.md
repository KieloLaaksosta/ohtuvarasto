# ohtuvarasto

[![status badge](https://github.com/kielolaaksosta/ohtuvarasto/actions/workflows/main.yml/badge.svg)](https://github.com/kielolaaksosta/ohtuvarasto/actions)

[![codecov](https://codecov.io/github/KieloLaaksosta/ohtuvarasto/graph/badge.svg?token=FG1OTY7EIE)](https://codecov.io/github/KieloLaaksosta/ohtuvarasto)

## Käyttöliittymä

Asenna riippuvuudet Python 3.14:llä ja käynnistä Flask-sovellus:

```bash
uv sync
uv run python src/web.py
```

Avaa selaimessa [http://127.0.0.1:5000](http://127.0.0.1:5000). Käyttöliittymässä voi luoda varastoja, tarkistaa niiden saldot sekä lisätä ja ottaa varastosta tuotteita. Tiedot ovat muistissa ja nollautuvat sovelluksen uudelleenkäynnistyksessä.

Testit suoritetaan komennolla `uv run pytest`.
