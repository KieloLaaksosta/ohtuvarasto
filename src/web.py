"""Flask user interface for managing warehouses."""

import math

from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from varasto import Varasto


def create_app():  # pylint: disable=too-many-statements
    """Create the warehouse application."""
    flask_app = Flask(__name__)
    flask_app.config["SECRET_KEY"] = "development-key"
    varastot = {}
    seuraava_id = 1

    @flask_app.get("/")
    def index():
        return render_template("index.html", varastot=varastot.values())

    @flask_app.post("/varastot")
    def luo_varasto():  # pylint: disable=too-many-statements
        nonlocal seuraava_id
        nimi = request.form.get("nimi", "").strip()
        try:
            tilavuus = float(request.form.get("tilavuus", ""))
        except (TypeError, ValueError):
            tilavuus = math.nan

        if not nimi:
            flash("Anna varastolle nimi.", "error")
        elif not math.isfinite(tilavuus) or tilavuus <= 0:
            flash("Kapasiteetin pitää olla positiivinen luku.", "error")
        else:
            varastot[seuraava_id] = {
                "id": seuraava_id,
                "nimi": nimi,
                "varasto": Varasto(tilavuus),
            }
            seuraava_id += 1
            flash(f"Varasto {nimi} luotiin.", "success")
        return redirect(url_for("index"))

    @flask_app.post("/varastot/<int:varasto_id>/<toiminto>")
    def paivita_varastoa(varasto_id, toiminto):  # pylint: disable=too-many-statements
        varasto = varastot.get(varasto_id)
        if varasto is None:
            abort(404)

        try:
            maara = float(request.form.get("maara", ""))
        except (TypeError, ValueError):
            maara = math.nan

        if toiminto not in ("lisaa", "ota"):
            abort(404)
        if not math.isfinite(maara) or maara <= 0:
            flash("Määrän pitää olla positiivinen luku.", "error")
        elif toiminto == "lisaa":
            varasto["varasto"].lisaa_varastoon(maara)
            flash(
                f"Varastoon {varasto['nimi']} lisättiin {maara:g}.",
                "success",
            )
        else:
            otettu = varasto["varasto"].ota_varastosta(maara)
            flash(
                f"Varastosta {varasto['nimi']} otettiin {otettu:g}.",
                "success",
            )
        return redirect(url_for("index"))

    return flask_app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
