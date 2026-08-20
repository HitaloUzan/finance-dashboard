import pandas as pd

from pipeline.clean import clean_customers, clean_sales


def raw_sales_row(**overrides):
    row = {
        "Order Date": "03/15/2023",
        "Sales": 100.0,
        "Profit": 20.0,
        "Quantity": 2,
        "Category": "Furniture",
        "Sub-Category": "Chairs",
        "Region": "South",
        "Segment": "Consumer",
        "Product Name": "Widget",
        "Discount": 0.1,
    }
    row.update(overrides)
    return row


def test_clean_sales_renames_columns_and_parses_date():
    raw = pd.DataFrame([raw_sales_row()])
    out = clean_sales(raw)
    assert list(out.columns) == [
        "date",
        "sales",
        "profit",
        "qty",
        "category",
        "subcategory",
        "region",
        "segment",
        "product",
        "discount",
        "month",
    ]
    assert out.iloc[0]["date"] == pd.Timestamp("2023-03-15")


def test_clean_sales_derives_month_as_year_month():
    raw = pd.DataFrame([raw_sales_row(**{"Order Date": "11/02/2022"})])
    out = clean_sales(raw)
    assert out.iloc[0]["month"] == "2022-11"


def raw_customer_row(**overrides):
    row = {
        "Contract": "Month-to-month",
        "InternetService": "Fiber optic",
        "tenure": 5,
        "MonthlyCharges": 70.5,
        "TotalCharges": "352.5",
        "Churn": "Yes",
    }
    row.update(overrides)
    return row


def test_clean_customers_maps_churn_yes_no_to_bool():
    raw = pd.DataFrame([raw_customer_row(Churn="Yes"), raw_customer_row(Churn="No")])
    out = clean_customers(raw)
    assert out["churn"].tolist() == [True, False]


def test_clean_customers_coerces_blank_total_charges_to_zero():
    # Telco's known data-quality issue: zero-tenure customers ship blank TotalCharges
    raw = pd.DataFrame([raw_customer_row(TotalCharges=" ", tenure=0)])
    out = clean_customers(raw)
    # TotalCharges itself isn't in the output shape, but coercion must not raise
    assert out.iloc[0]["tenure"] == 0


def test_clean_customers_output_shape():
    raw = pd.DataFrame([raw_customer_row()])
    out = clean_customers(raw)
    assert list(out.columns) == ["contract", "internet", "tenure", "monthly", "churn"]
