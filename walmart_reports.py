"""
Walmart BI - Python Visualization Reports (Final v5)
=====================================================
WALMART_FACT_TABLE : STORE_ID, DEPT_ID, DATE_ID, STORE_DATE, STORE_WEEKLY_SALES,
                     FUEL_PRICE, STORE_TEMPERATURE, UNEMPLOYMENT, CPI, MARKDOWN1-5
WALMART_STORE_DIM  : STORE_ID, DEPT_ID, STORE_TYPE, STORE_SIZE
WALMART_DATE_DIM   : DATE_ID, STORE_DATE, ISHOLIDAY

Install:
  pip3 install pandas plotly seaborn matplotlib sqlalchemy snowflake-sqlalchemy python-dotenv
"""

import os
import warnings
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import plotly.express as px
from sqlalchemy import create_engine, text
from snowflake.sqlalchemy import URL
from dotenv import load_dotenv

warnings.filterwarnings("ignore")
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

print("PASSWORD loaded:", "YES" if os.getenv("SNOWFLAKE_PASSWORD") else "NO")
print("USER loaded    :", os.getenv("SNOWFLAKE_USER"))

# ── CONNECTION ────────────────────────────────────────────────────────────────

def get_engine():
    return create_engine(URL(
        account   = os.getenv("SNOWFLAKE_ACCOUNT"),
        user      = os.getenv("SNOWFLAKE_USER"),
        password  = os.getenv("SNOWFLAKE_PASSWORD"),
        database  = os.getenv("SNOWFLAKE_DATABASE"),
        warehouse = os.getenv("SNOWFLAKE_WAREHOUSE"),
        role      = os.getenv("SNOWFLAKE_ROLE"),
        schema    = os.getenv("SNOWFLAKE_SCHEMA"),
    ))

def run_query(sql: str) -> pd.DataFrame:
    engine = get_engine()
    with engine.connect() as conn:
        df = pd.read_sql(text(sql), conn)
    df.columns = [c.upper() for c in df.columns]
    return df

# ── SHARED STYLE ──────────────────────────────────────────────────────────────
sns.set_theme(style="whitegrid", palette="muted")
PLOTLY_TEMPLATE = "plotly_white"
DB = "WALMART_DB.dbt_JApril"

def save_mpl(fig, name):
    fig.tight_layout()
    fig.savefig(f"{name}.png", dpi=150)
    print(f"  ✅ Saved {name}.png")
    plt.close(fig)

def save_plotly(fig, name):
    fig.write_html(f"{name}.html")
    print(f"  ✅ Saved {name}.html")


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 1 — Weekly Sales by Store and Holiday
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 1: Weekly Sales by Store and Holiday")

df1 = run_query(f"""
    SELECT
        f.STORE_ID,
        d.ISHOLIDAY,
        SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    JOIN {DB}.WALMART_DATE_DIM   d ON f.DATE_ID = d.DATE_ID
    GROUP BY f.STORE_ID, d.ISHOLIDAY
    ORDER BY f.STORE_ID
""")

df1['HOLIDAY'] = df1['ISHOLIDAY'].astype(str).str.upper().map(
    {'TRUE': 'Holiday', 'FALSE': 'Non-Holiday',
     '1': 'Holiday', '0': 'Non-Holiday'}
).fillna('Non-Holiday')

fig = px.bar(
    df1, x='STORE_ID', y='WEEKLY_SALES', color='HOLIDAY',
    barmode='group',
    title='Weekly Sales by Store and Holiday',
    labels={'WEEKLY_SALES': 'Weekly Sales ($)', 'STORE_ID': 'Store'},
    color_discrete_map={'Holiday': '#e63946', 'Non-Holiday': '#457b9d'},
    template=PLOTLY_TEMPLATE
)
save_plotly(fig, 'report1_sales_store_holiday')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 2 — Weekly Sales by Temperature and Year
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 2: Weekly Sales by Temperature and Year")

df2 = run_query(f"""
    SELECT
        YEAR(f.STORE_DATE)              AS YEAR,
        ROUND(f.STORE_TEMPERATURE, 0)   AS TEMPERATURE,
        SUM(f.STORE_WEEKLY_SALES)       AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY 1, 2
    ORDER BY 2
""")

df2['YEAR'] = df2['YEAR'].astype(str)

fig = px.scatter(
    df2, x='TEMPERATURE', y='WEEKLY_SALES', color='YEAR',
    title='Weekly Sales by Temperature and Year',
    labels={'WEEKLY_SALES': 'Weekly Sales ($)', 'TEMPERATURE': 'Temperature (°F)'},
    trendline='ols',
    template=PLOTLY_TEMPLATE
)
save_plotly(fig, 'report2_sales_temperature_year')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 3 — Weekly Sales by Store Size
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 3: Weekly Sales by Store Size")

df3 = run_query(f"""
    SELECT
        s.STORE_SIZE,
        SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    JOIN {DB}.WALMART_STORE_DIM  s ON f.STORE_ID = s.STORE_ID
    GROUP BY s.STORE_SIZE
    ORDER BY s.STORE_SIZE
""")

fig, ax = plt.subplots(figsize=(12, 5))
sns.barplot(data=df3, x='STORE_SIZE', y='WEEKLY_SALES', palette='Blues_d', ax=ax)
ax.set_title('Weekly Sales by Store Size', fontsize=14, fontweight='bold')
ax.set_xlabel('Store Size (sq ft)')
ax.set_ylabel('Total Weekly Sales ($)')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
plt.xticks(rotation=45)
save_mpl(fig, 'report3_sales_store_size')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 4 — Weekly Sales by Store Type and Month
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 4: Weekly Sales by Store Type and Month")

df4 = run_query(f"""
    SELECT
        s.STORE_TYPE,
        MONTH(f.STORE_DATE)           AS MONTH,
        SUM(f.STORE_WEEKLY_SALES)     AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    JOIN {DB}.WALMART_STORE_DIM  s ON f.STORE_ID = s.STORE_ID
    GROUP BY s.STORE_TYPE, MONTH(f.STORE_DATE)
    ORDER BY s.STORE_TYPE, MONTH(f.STORE_DATE)
""")

month_map = {1:'Jan',2:'Feb',3:'Mar',4:'Apr',5:'May',6:'Jun',
             7:'Jul',8:'Aug',9:'Sep',10:'Oct',11:'Nov',12:'Dec'}
df4['MONTH_NAME'] = df4['MONTH'].map(month_map)

fig = px.line(
    df4, x='MONTH_NAME', y='WEEKLY_SALES', color='STORE_TYPE',
    title='Weekly Sales by Store Type and Month',
    labels={'WEEKLY_SALES': 'Weekly Sales ($)', 'MONTH_NAME': 'Month'},
    markers=True,
    category_orders={'MONTH_NAME': list(month_map.values())},
    template=PLOTLY_TEMPLATE
)
save_plotly(fig, 'report4_sales_type_month')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 5 — Markdown Sales by Year and Store
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 5: Markdown Sales by Year and Store")

df5 = run_query(f"""
    SELECT
        YEAR(f.STORE_DATE)                               AS YEAR,
        f.STORE_ID,
        SUM(NVL(f.MARKDOWN1,0) + NVL(f.MARKDOWN2,0) +
            NVL(f.MARKDOWN3,0) + NVL(f.MARKDOWN4,0) +
            NVL(f.MARKDOWN5,0))                          AS TOTAL_MARKDOWN
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY 1, 2
    ORDER BY 1, 2
""")

df5['YEAR'] = df5['YEAR'].astype(str)

fig = px.bar(
    df5, x='STORE_ID', y='TOTAL_MARKDOWN', color='YEAR',
    barmode='group',
    title='Markdown Sales by Year and Store',
    labels={'TOTAL_MARKDOWN': 'Total Markdown ($)', 'STORE_ID': 'Store'},
    template=PLOTLY_TEMPLATE
)
save_plotly(fig, 'report5_markdown_year_store')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 6 — Weekly Sales by Store Type
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 6: Weekly Sales by Store Type")

df6 = run_query(f"""
    SELECT
        s.STORE_TYPE,
        SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    JOIN {DB}.WALMART_STORE_DIM  s ON f.STORE_ID = s.STORE_ID
    GROUP BY s.STORE_TYPE
""")

fig, ax = plt.subplots(figsize=(7, 7))
ax.pie(
    df6['WEEKLY_SALES'],
    labels=df6['STORE_TYPE'],
    autopct='%1.1f%%',
    colors=sns.color_palette('Set2', len(df6)),
    startangle=140,
    wedgeprops={'edgecolor': 'white', 'linewidth': 2}
)
ax.set_title('Weekly Sales Distribution by Store Type', fontsize=14, fontweight='bold')
save_mpl(fig, 'report6_sales_store_type')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 7 — Fuel Price by Year
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 7: Fuel Price by Year")

df7 = run_query(f"""
    SELECT
        YEAR(f.STORE_DATE)          AS YEAR,
        ROUND(AVG(f.FUEL_PRICE), 3) AS AVG_FUEL_PRICE,
        ROUND(MIN(f.FUEL_PRICE), 3) AS MIN_FUEL_PRICE,
        ROUND(MAX(f.FUEL_PRICE), 3) AS MAX_FUEL_PRICE
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY 1
    ORDER BY 1
""")

fig, ax = plt.subplots(figsize=(9, 5))
ax.bar(df7['YEAR'], df7['AVG_FUEL_PRICE'], color='#2a9d8f', label='Avg Price')
ax.errorbar(
    df7['YEAR'], df7['AVG_FUEL_PRICE'],
    yerr=[df7['AVG_FUEL_PRICE'] - df7['MIN_FUEL_PRICE'],
          df7['MAX_FUEL_PRICE'] - df7['AVG_FUEL_PRICE']],
    fmt='none', color='black', capsize=5, label='Min/Max Range'
)
ax.set_title('Fuel Price by Year (Avg with Min/Max Range)', fontsize=14, fontweight='bold')
ax.set_xlabel('Year')
ax.set_ylabel('Fuel Price ($)')
ax.legend()
ax.set_xticks(df7['YEAR'])
save_mpl(fig, 'report7_fuel_price_year')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 8 — Weekly Sales by Year, Month and Date
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 8: Weekly Sales by Year, Month and Date")

df8 = run_query(f"""
    SELECT
        f.STORE_DATE,
        YEAR(f.STORE_DATE)          AS YEAR,
        MONTH(f.STORE_DATE)         AS MONTH,
        SUM(f.STORE_WEEKLY_SALES)   AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY f.STORE_DATE, YEAR(f.STORE_DATE), MONTH(f.STORE_DATE)
    ORDER BY f.STORE_DATE
""")

df8['STORE_DATE'] = pd.to_datetime(df8['STORE_DATE'])
df8['YEAR'] = df8['YEAR'].astype(str)

fig = px.line(
    df8, x='STORE_DATE', y='WEEKLY_SALES', color='YEAR',
    title='Weekly Sales by Year, Month and Date',
    labels={'WEEKLY_SALES': 'Weekly Sales ($)', 'STORE_DATE': 'Date'},
    template=PLOTLY_TEMPLATE
)
fig.update_xaxes(rangeslider_visible=True)
save_plotly(fig, 'report8_sales_year_month_date')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 9 — Weekly Sales by CPI
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 9: Weekly Sales by CPI")

df9 = run_query(f"""
    SELECT
        ROUND(f.CPI, 1)           AS CPI,
        SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY ROUND(f.CPI, 1)
    ORDER BY CPI
""")

fig = px.scatter(
    df9, x='CPI', y='WEEKLY_SALES',
    title='Weekly Sales by CPI',
    labels={'WEEKLY_SALES': 'Weekly Sales ($)', 'CPI': 'Consumer Price Index (CPI)'},
    trendline='ols',
    color_discrete_sequence=['#e76f51'],
    template=PLOTLY_TEMPLATE
)
save_plotly(fig, 'report9_sales_cpi')


# ══════════════════════════════════════════════════════════════════════════════
# REPORT 10 — Department Wise Weekly Sales
# ══════════════════════════════════════════════════════════════════════════════
print("\n📊 Report 10: Department Wise Weekly Sales")

df10 = run_query(f"""
    SELECT
        f.DEPT_ID,
        SUM(f.STORE_WEEKLY_SALES) AS WEEKLY_SALES
    FROM {DB}.WALMART_FACT_TABLE f
    GROUP BY f.DEPT_ID
    ORDER BY WEEKLY_SALES DESC
    LIMIT 20
""")

fig, ax = plt.subplots(figsize=(14, 6))
sns.barplot(data=df10, x='DEPT_ID', y='WEEKLY_SALES', palette='viridis', ax=ax)
ax.set_title('Top 20 Departments by Weekly Sales', fontsize=14, fontweight='bold')
ax.set_xlabel('Department ID')
ax.set_ylabel('Total Weekly Sales ($)')
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'${x:,.0f}'))
save_mpl(fig, 'report10_dept_weekly_sales')


print("\n🎉 All 10 reports generated successfully!")