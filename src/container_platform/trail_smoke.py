"""Trail Supply semantic assertions and bounded runtime observations.

Only called by the existing opt-in runner after ordinary validation succeeds.
HTML amounts establish displayed totals, never the exact payment RPC amount.
"""

from datetime import datetime, timezone
from decimal import Decimal
from html.parser import HTMLParser
import json
import re

from .smoke_transport import SmokeError, remaining
from .intake import SOURCE


class Totals(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.values, self.kind, self.label, self.parts = {}, None, "", []
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        if tag in ("dt", "dd"):
            self.kind, self.parts = tag, []

    def handle_data(self, data):
        if self.kind:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.kind:
            value = " ".join(" ".join(self.parts).split())
            if tag == "dt":
                self.label = value
            else:
                self.values[self.label] = value
            self.kind = None


def amount(value, expected):
    match = re.fullmatch(r"\s*(?:USD|EUR|\$|€)?\s*(\d+\.\d{2})\s*(?:USD|EUR)?\s*", value)
    return match is not None and Decimal(match[1]) == Decimal(expected)


def matches_repo_digest(reference, observed):
    """Docker may omit the default Hub domain; repository and digest stay exact."""
    return isinstance(observed, str) and observed in (reference, reference.removeprefix("docker.io/"))


def flow(session, deadline, results):
    from .smoke import Page, require, PRODUCT

    def request(path, form=None):
        return session.request(path, deadline, form)

    home = Page(request("/"))
    require("Trail Supply" in home.words and "/product/" + PRODUCT in home.links, "frontend_catalog_missing")
    results.append("trail_catalog_pass")
    product = Page(request("/product/" + PRODUCT))
    require(product.inputs.get("product_id") == PRODUCT and "Trail Lantern" in product.words, "product_selection_failed")
    results.append("trail_product_pass")
    request("/cart/empty", {})
    require("Your cart is taking a breather." in Page(request("/cart")).words, "cart_empty_failed")
    request("/setCurrency", {"currency_code": "USD"})
    request("/cart", {"product_id": PRODUCT, "quantity": "2"})
    cart_body = request("/cart")
    cart = Page(cart_body)
    require("SKU " + PRODUCT in cart.words and "Quantity: 2" in cart.words and "Trail Lantern" in cart.words,
            "cart_add_semantics_failed")
    require(amount(Totals(cart_body).values.get("Total USD", ""), "86.99"), "usd_total_failed")
    results.append("trail_cart_usd_pass")
    request("/cart/empty", {})
    require("Your cart is taking a breather." in Page(request("/cart")).words, "cart_remove_failed")
    results.append("trail_cart_remove_pass")
    request("/cart", {"product_id": PRODUCT, "quantity": "2"})
    request("/setCurrency", {"currency_code": "EUR"})
    cart_body = request("/cart")
    totals = Totals(cart_body).values
    require(amount(totals.get("Total EUR", ""), "76.95") and amount(totals.get("Shipping estimate", ""), "7.95"),
            "eur_total_failed")
    results.append("trail_currency_display_pass")
    order_body = request("/cart/checkout", {
        "email": "smoke@example.invalid", "street_address": "123 Demo Trail", "zip_code": "10001",
        "city": "Demo Valley", "state": "CA", "country": "Canada",
        "credit_card_number": "4111111111111111", "credit_card_expiration_month": "12",
        "credit_card_expiration_year": str(datetime.now(timezone.utc).year + 2), "credit_card_cvv": "123",
    })
    order, totals = Page(order_body), Totals(order_body).values
    require("Adventure, confirmed." in order.words
            and re.fullmatch(r"[a-zA-Z0-9-]{8,}", totals.get("Confirmation #", ""))
            and re.fullmatch(r"[a-zA-Z0-9-]{4,}", totals.get("Simulated tracking #", ""))
            and "EUR" in totals.get("Demo total", "") and amount(totals.get("Demo total", ""), "76.95"),
            "checkout_confirmation_missing")
    require("Your cart is taking a breather." in Page(request("/cart")).words, "checkout_cart_not_cleared")
    results.append("trail_checkout_display_pass")


def identities(docker, images, configs, deadline, completed=(), observations=None):
    from .smoke import checked, decoded, require
    records = observations if observations is not None else []
    records.clear()
    template = ('{"image":{{json .Image}},"reference":{{json .Config.Image}},'
                '"restarts":{{json .RestartCount}},"oom":{{json .State.OOMKilled}},'
                '"state":{{json .State.Status}},"exit":{{json .State.ExitCode}},'
                '"project":{{json (index .Config.Labels "com.docker.compose.project")}},'
                '"service":{{json (index .Config.Labels "com.docker.compose.service")}}}')
    image_fields = ('{"id":{{json .Id}},"digests":{{json .RepoDigests}},"os":{{json .Os}},'
                    '"arch":{{json .Architecture}}')
    for name in sorted(images):
        try:
            ids = checked(docker.compose(["ps", "--all", "--quiet", name], deadline), "container_query_failed").decode("ascii").split()
        except UnicodeDecodeError:
            raise SmokeError("container_identity_invalid") from None
        require(len(ids) == 1 and re.fullmatch(r"[0-9a-f]{12,64}", ids[0]), "container_identity_missing")
        state = decoded(checked(docker.raw(["inspect", "--format", template, ids[0]], deadline), "container_inspect_failed"))
        # Redis is third-party and need not carry the application's OCI revision label.
        image_template = image_fields
        if name != "redis-cart":
            image_template += ',"source":{{json (index .Config.Labels "org.opencontainers.image.revision")}}'
        image_template += "}"
        image = decoded(checked(docker.raw(["image", "inspect", "--format", image_template, images[name]], deadline), "image_inspect_failed"))
        require(isinstance(state, dict) and isinstance(image, dict) and isinstance(image.get("digests"), list), "docker_output_invalid")
        require(state.get("project") == docker.project and state.get("service") == name, "container_scope_mismatch")
        require(state.get("reference") == images[name] and state.get("image") == configs[name]
                and image.get("id") == configs[name]
                and any(matches_repo_digest(images[name], digest) for digest in image["digests"])
                and image.get("os") == "linux" and image.get("arch") == "amd64", "actual_image_identity_mismatch")
        if name != "redis-cart":
            require(image.get("source") == SOURCE, "actual_source_identity_mismatch")
        records.append({"service": name, "configDigest": configs[name],
                        "restartCount": state.get("restarts") if type(state.get("restarts")) is int else None,
                        "oomKilled": state.get("oom") if type(state.get("oom")) is bool else None,
                        "state": state.get("state") if state.get("state") in ("running", "exited", "restarting", "dead", "paused", "created") else "unknown"})
        expected_state = "exited" if name in completed else "running"
        require(type(state.get("restarts")) is int and state["restarts"] == 0 and state.get("oom") is False
                and state.get("state") == expected_state
                and (name not in completed or state.get("exit") == 0), "service_health_observation_failed")
    return records


def diagnostics(docker, services, deadline):
    """No raw lines/messages, IDs, URLs, request data or arbitrary attributes leave this boundary."""
    from .smoke import checked
    result = []
    allowed = {"startup", "configuration", "dependency", "application"}
    for name in sorted(services):
        data = checked(docker.compose(["logs", "--no-color", "--no-log-prefix", "--tail", "50", name], deadline), "diagnostic_query_failed")
        counts = {"WARN": 0, "ERROR": 0, "FATAL": 0}
        categories = set()
        for line in data.splitlines()[:50]:
            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    continue
                severity = record.get("severity", record.get("level"))
                if isinstance(severity, str) and severity.upper() in counts:
                    counts[severity.upper()] += 1
                category = record.get("category")
                if isinstance(category, str) and category in allowed:
                    categories.add(category)
            except (ValueError, TypeError):
                continue
        result.append({"service": name, "severityCounts": counts, "categories": sorted(categories)})
    return result


def load(docker, images, configs, deadline, clock, sleep, observations):
    from .smoke import checked, decoded, require
    checked(docker.compose(["up", "--detach", "--no-build", "--pull", "never", "--no-deps", "loadgenerator"], deadline), "load_start_failed")
    # Start duration after successful creation; startup time is not counted as load.
    end = clock() + 30
    while clock() < end:
        identities(docker, images, configs, deadline, observations=observations)
        budget = remaining(deadline, clock)
        delay = min(1, end - clock(), budget)
        if delay > 0:
            sleep(delay)
    checked(docker.compose(["stop", "--timeout", "20", "loadgenerator"], deadline), "load_stop_failed")
    rows = decoded(checked(docker.compose(["ps", "--all", "--format", "json", "loadgenerator"], deadline), "load_state_failed"))
    if isinstance(rows, dict):
        rows = [rows]
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict) and rows[0].get("Service") == "loadgenerator"
            and rows[0].get("State") == "exited" and rows[0].get("ExitCode") == 0, "load_termination_failed")
    identities(docker, images, configs, deadline, completed=("loadgenerator",), observations=observations)
