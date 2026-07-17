"""
Generates a small synthetic dataset matching the exact Olist schema
(orders, order_items, products, customers, order_payments,
product_category_name_translation) for local development and demoing
the Business Health Scanner without needing the full ~90MB real dataset.

Swap this for the real Olist XLSX exports in data/raw/ before producing
a real client-facing report — this is fixture data only.
"""
import random
import string
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

N_CUSTOMERS_UNIQUE = 260          # distinct people
N_ORDERS = 520                    # some people order more than once
N_PRODUCTS = 90
CATEGORIES_PT = [
    "cama_mesa_banho", "beleza_saude", "esporte_lazer", "moveis_decoracao",
    "informatica_acessorios", "utilidades_domesticas", "relogios_presentes",
    "telefonia", "brinquedos", "cool_stuff",
]
CATEGORY_TRANSLATION = {
    "cama_mesa_banho": "bed_bath_table",
    "beleza_saude": "health_beauty",
    "esporte_lazer": "sports_leisure",
    "moveis_decoracao": "furniture_decor",
    "informatica_acessorios": "computers_accessories",
    "utilidades_domesticas": "housewares",
    "relogios_presentes": "watches_gifts",
    "telefonia": "telephony",
    "brinquedos": "toys",
    "cool_stuff": "cool_stuff",
}
STATES = ["SP", "RJ", "MG", "RS", "PR", "SC", "BA", "DF"]
CITIES = ["sao paulo", "rio de janeiro", "belo horizonte", "porto alegre",
          "curitiba", "florianopolis", "salvador", "brasilia"]
PAYMENT_TYPES = ["credit_card", "boleto", "voucher", "debit_card"]
ORDER_STATUSES = ["delivered"] * 90 + ["shipped"] * 4 + ["canceled"] * 3 + ["unavailable"] * 3


def rand_id(prefix, n=32):
    return prefix + "".join(random.choices(string.hexdigits.lower(), k=n))


def main():
    start = datetime(2025, 1, 1)
    end = datetime(2026, 7, 12)  # mid-month on purpose: exercises the partial-period guard
    span_days = (end - start).days

    # ---- customers: N unique people, each with 1+ customer_id (Olist quirk) ----
    unique_ids = [rand_id("uniq_", 24) for _ in range(N_CUSTOMERS_UNIQUE)]
    customers_rows = []
    customer_id_pool = []  # (customer_id, customer_unique_id)
    for uid in unique_ids:
        n_ids = np.random.choice([1, 1, 1, 2, 3], p=[0.55, 0.2, 0.15, 0.07, 0.03])
        for _ in range(n_ids):
            cid = rand_id("cust_", 24)
            city_idx = random.randrange(len(CITIES))
            customers_rows.append({
                "customer_id": cid,
                "customer_unique_id": uid,
                "customer_zip_code_prefix": random.randint(10000, 99999),
                "customer_city": CITIES[city_idx],
                "customer_state": STATES[city_idx % len(STATES)],
            })
            customer_id_pool.append(cid)
    customers = pd.DataFrame(customers_rows)

    # ---- products ----
    products_rows = []
    product_ids = []
    for _ in range(N_PRODUCTS):
        pid = rand_id("prod_", 24)
        product_ids.append(pid)
        products_rows.append({
            "product_id": pid,
            "product_category_name": random.choice(CATEGORIES_PT),
            "product_name_lenght": random.randint(20, 60),
            "product_description_lenght": random.randint(100, 800),
            "product_photos_qty": random.randint(1, 6),
            "product_weight_g": random.randint(100, 8000),
            "product_length_cm": random.randint(10, 60),
            "product_height_cm": random.randint(5, 40),
            "product_width_cm": random.randint(10, 50),
        })
    products = pd.DataFrame(products_rows)
    # give each product a "base price" and a trend bias for realistic revenue shape
    base_price = {pid: round(random.uniform(15, 450), 2) for pid in product_ids}
    trend_bias = {pid: random.choice([-1, -1, 0, 0, 0, 1, 1, 1]) for pid in product_ids}  # -1 declining,1 growing

    # ---- orders + order_items + payments ----
    orders_rows, items_rows, payments_rows = [], [], []
    # weight recent months slightly higher purchase timestamp density to give a mild growth trend
    day_offsets = np.random.triangular(0, span_days * 0.8, span_days, N_ORDERS).astype(int)

    for i in range(N_ORDERS):
        oid = rand_id("ord_", 24)
        cust = random.choice(customer_id_pool)
        purchase_dt = start + timedelta(days=int(day_offsets[i]), hours=random.randint(0, 23))
        status = random.choice(ORDER_STATUSES)
        approved_dt = purchase_dt + timedelta(hours=random.randint(1, 48))
        carrier_dt = approved_dt + timedelta(days=random.randint(1, 3))
        delivered_dt = carrier_dt + timedelta(days=random.randint(2, 12))
        estimated_dt = purchase_dt + timedelta(days=random.randint(10, 25))

        orders_rows.append({
            "order_id": oid,
            "customer_id": cust,
            "order_status": status,
            "order_purchase_timestamp": purchase_dt,
            "order_approved_at": approved_dt if status != "unavailable" else pd.NaT,
            "order_delivered_carrier_date": carrier_dt if status == "delivered" else pd.NaT,
            "order_delivered_customer_date": delivered_dt if status == "delivered" else pd.NaT,
            "order_estimated_delivery_date": estimated_dt,
        })

        n_items = np.random.choice([1, 1, 2, 2, 3], p=[0.45, 0.25, 0.2, 0.07, 0.03])
        order_total = 0.0
        for item_seq in range(1, n_items + 1):
            pid = random.choice(product_ids)
            # apply a mild time trend to price realism (not needed for correctness, just variety)
            months_from_start = (purchase_dt - start).days / 30
            drift = 1 + trend_bias[pid] * 0.01 * months_from_start
            price = round(max(5, base_price[pid] * drift * random.uniform(0.9, 1.1)), 2)
            freight = round(random.uniform(7, 45), 2)
            order_total += price
            items_rows.append({
                "order_id": oid,
                "order_item_id": item_seq,
                "product_id": pid,
                "seller_id": rand_id("sell_", 24),
                "shipping_limit_date": approved_dt + timedelta(days=random.randint(1, 5)),
                "price": price,
                "freight_value": freight,
            })

        # payments: 1-3 installments/rows summing to > order_total (freight incl.) roughly
        n_pay = np.random.choice([1, 1, 2], p=[0.75, 0.15, 0.10])
        remaining = round(order_total + sum(r["freight_value"] for r in items_rows if r["order_id"] == oid), 2)
        ptype = random.choice(PAYMENT_TYPES)
        for seq in range(1, n_pay + 1):
            chunk = round(remaining / n_pay, 2) if seq < n_pay else round(remaining - round(remaining / n_pay, 2) * (n_pay - 1), 2)
            payments_rows.append({
                "order_id": oid,
                "payment_sequential": seq,
                "payment_type": ptype,
                "payment_installments": random.randint(1, 6) if ptype == "credit_card" else 1,
                "payment_value": chunk,
            })

    orders = pd.DataFrame(orders_rows)
    order_items = pd.DataFrame(items_rows)
    order_payments = pd.DataFrame(payments_rows)
    category_translation = pd.DataFrame([
        {"product_category_name": k, "product_category_name_english": v}
        for k, v in CATEGORY_TRANSLATION.items()
    ])

    # ---- inject realistic messiness the ETL is supposed to handle ----
    # a few duplicate rows
    order_items = pd.concat([order_items, order_items.sample(5, random_state=1)], ignore_index=True)
    payments_dupe = order_payments.sample(4, random_state=2)
    order_payments = pd.concat([order_payments, payments_dupe], ignore_index=True)
    # a few missing category names
    products.loc[products.sample(3, random_state=3).index, "product_category_name"] = np.nan
    # a few missing delivered_customer_date on delivered orders (data entry gaps)
    delivered_idx = orders[orders.order_status == "delivered"].sample(4, random_state=4).index
    orders.loc[delivered_idx, "order_delivered_customer_date"] = pd.NaT

    out = "data/raw/sample"
    customers.to_excel(f"{out}/olist_customers_dataset.xlsx", index=False)
    orders.to_excel(f"{out}/olist_orders_dataset.xlsx", index=False)
    order_items.to_excel(f"{out}/olist_order_items_dataset.xlsx", index=False)
    order_payments.to_excel(f"{out}/olist_order_payments_dataset.xlsx", index=False)
    products.to_excel(f"{out}/olist_products_dataset.xlsx", index=False)
    category_translation.to_excel(f"{out}/product_category_name_translation.xlsx", index=False)

    print("Sample data written to", out)
    print("customers:", customers.shape, "| unique people:", customers.customer_unique_id.nunique())
    print("orders:", orders.shape, "| delivered:", (orders.order_status == "delivered").sum())
    print("order_items:", order_items.shape)
    print("order_payments:", order_payments.shape)
    print("products:", products.shape)


if __name__ == "__main__":
    main()
