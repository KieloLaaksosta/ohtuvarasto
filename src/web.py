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


def create_app():
    """Create the warehouse application."""
    flask_app = Flask(__name__)
    flask_app.config["SECRET_KEY"] = "development-key"
    varastot = {}

    register_routes(flask_app, varastot)
    return flask_app


def register_routes(flask_app, varastot):
    """Register routes that operate on the in-memory warehouse collection."""
    flask_app.add_url_rule("/", view_func=create_index_handler(varastot))
    flask_app.add_url_rule(
        "/varastot",
        view_func=create_create_warehouse_handler(varastot),
        methods=["POST"],
    )
    flask_app.add_url_rule(
        "/varastot/<int:varasto_id>/<toiminto>",
        view_func=create_update_stock_handler(varastot),
        methods=["POST"],
    )


def create_index_handler(varastot):
    """Create the handler for the warehouse overview page."""
    def index():
        return render_template("index.html", varastot=varastot.values())

    return index


def create_create_warehouse_handler(varastot):
    """Create the handler for warehouse creation requests."""
    def luo_varasto():
        data = parse_warehouse_form(request.form)
        if data is not None:
            nimi, tilavuus = data
            varasto_id = max(varastot, default=0) + 1
            varastot[varasto_id] = {
                "id": varasto_id,
                "nimi": nimi,
                "varasto": Varasto(tilavuus),
            }
            flash(f"Varasto {nimi} luotiin.", "success")
        return redirect(url_for("index"))

    return luo_varasto


def create_update_stock_handler(varastot):
    """Create the handler for stock updates."""
    def paivita_varastoa(varasto_id, toiminto):
        varasto = varastot.get(varasto_id)
        if varasto is None or toiminto not in ("lisaa", "ota"):
            abort(404)

        maara = parse_positive_number(request.form.get("maara", ""))
        if maara is None:
            flash("Määrän pitää olla positiivinen luku.", "error")
        else:
            update_stock(varasto, toiminto, maara)
        return redirect(url_for("index"))

    return paivita_varastoa


def parse_warehouse_form(form):
    """Validate warehouse form data and return its name and capacity."""
    nimi = form.get("nimi", "").strip()
    tilavuus = parse_positive_number(form.get("tilavuus", ""))

    if not nimi:
        flash("Anna varastolle nimi.", "error")
        return None
    if tilavuus is None:
        flash("Kapasiteetin pitää olla positiivinen luku.", "error")
        return None
    return nimi, tilavuus


def parse_positive_number(value):
    """Parse a finite positive number.

    Return None when the input is invalid.
    """
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def update_stock(varasto, toiminto, maara):
    """Apply a stock operation and show the resulting amount to the user."""
    if toiminto == "lisaa":
        varasto["varasto"].lisaa_varastoon(maara)
        flash(
            f"Varastoon {varasto['nimi']} lisättiin {maara:g}.",
            "success",
        )
        return

    otettu = varasto["varasto"].ota_varastosta(maara)
    flash(
        f"Varastosta {varasto['nimi']} otettiin {otettu:g}.",
        "success",
    )


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
