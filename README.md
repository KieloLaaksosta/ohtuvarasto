# ohtuvarasto

## Web-käyttöliittymä

Käynnistä varastosovellus projektin juurihakemistosta:

```bash
uv run python src/web.py
```

Avaa sen jälkeen selaimessa [http://127.0.0.1:8000](http://127.0.0.1:8000). Käyttöliittymässä voit luoda nimettyjä varastoja, tarkastella niiden saldoa ja lisätä tai ottaa tavaraa. Varastot säilyvät muistissa palvelimen käynnissäolon ajan. Palvelin kuunnellaan oletuksena vain paikallisessa osoitteessa.

JSON-rajapinnan varastolista on osoitteessa `GET /api/varastot`. Luo varasto pyynnöllä `POST /api/varastot` ja JSON-rungolla `{"name":"Mehu","capacity":200}`. Tavaraa voi lisätä tai ottaa osoitteissa `POST /api/varastot/{id}/lisaa` ja `POST /api/varastot/{id}/ota`, JSON-rungolla `{"amount":10}`.

[![status badge](https://github.com/kielolaaksosta/ohtuvarasto/actions/workflows/main.yml/badge.svg)](https://github.com/kielolaaksosta/ohtuvarasto/actions)

[![codecov](https://codecov.io/github/KieloLaaksosta/ohtuvarasto/graph/badge.svg?token=FG1OTY7EIE)](https://codecov.io/github/KieloLaaksosta/ohtuvarasto)
