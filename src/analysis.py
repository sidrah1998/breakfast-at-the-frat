"""
Breakfast at the Frat: pricing & promotion analysis
====================================================
Answers the 11 questions in dunnhumby's user guide using weekly store scanner data.

Run from the repo root, after src/prepare_data.py:
    python src/analysis.py

Writes every chart to charts/ and every result table to outputs/.
The full write-up of the findings is in README.md.
"""



########################################################################################
# Step 1 — Load the three tables
########################################################################################

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import StrMethodFormatter
import statsmodels.formula.api as smf
import statsmodels.api as sm

warnings.filterwarnings("ignore")
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)
pd.set_option("display.float_format", lambda v: f"{v:,.2f}")

ROOT = Path(__file__).resolve().parents[1]
DATA, CHARTS, OUT = ROOT / "data" / "processed", ROOT / "charts", ROOT / "outputs"
CHARTS.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)

tx = pd.read_csv(DATA / "transactions.csv", parse_dates=["week_end_date"])
products = pd.read_csv(DATA / "products.csv")
stores = pd.read_csv(DATA / "stores.csv").rename(columns={"store_id": "store_num"})

print(f"transactions: {len(tx):,} rows | products: {len(products)} | stores: {len(stores)}")
print(f"weeks: {tx.week_end_date.nunique()} ({tx.week_end_date.min():%b %Y} to {tx.week_end_date.max():%b %Y})")
print(tx.head())



########################################################################################
# Step 2 — Join the tables and add readable names
########################################################################################

BRANDS = {"PL": "Private Label", "GM": "General Mills", "NWMN OWN": "Newman's Own", "RLDGLD": "Rold Gold",
          "QKER": "Quaker", "COLG": "Colgate", "CREST": "Crest", "SCOPE": "Scope", "KELL": "Kellogg's",
          "ACT": "ACT", "SHURGD": "Shurgd", "MKSL": "MKSL", "DIGIORNO": "DiGiorno", "DIGRN": "DiGiorno",
          "FRSC": "Freschetta", "SNYDR": "Snyder's", "LSTRNE": "Listerine", "POST": "Post", "HMRN": "Home Run Inn"}
CATS = {"BAG SNACKS": "Pretzels", "COLD CEREAL": "Cold cereal", "FROZEN PIZZA": "Frozen pizza",
        "ORAL HYGIENE PRODUCTS": "Mouthwash"}

def brand_of(desc):
    for prefix in sorted(BRANDS, key=len, reverse=True):
        if desc.startswith(prefix + " ") or desc == prefix:
            return BRANDS[prefix], desc[len(prefix):].strip()
    return desc.split()[0].title(), desc

products[["brand", "item"]] = products.description.apply(lambda d: pd.Series(brand_of(d)))
# Cereal and mouthwash are split into their subcategories, so we analyse 7 groups ("segments").
# Pretzels and frozen pizza each have only one subcategory, so they stay as they are.
SUBS = {"KIDS CEREAL": "Cereal: Kids", "ALL FAMILY CEREAL": "Cereal: Family", "ADULT CEREAL": "Cereal: Adult",
        "MOUTHWASHES (ANTISEPTIC)": "Mouthwash: Antiseptic", "MOUTHWASH/RINSES AND SPRAYS": "Mouthwash: Rinses & sprays"}
products["category4"] = products.category.map(CATS)
products["cat_name"] = products.sub_category.map(SUBS).fillna(products.category4)
products["product"] = products.brand + " " + products.item.str.title() + " " + products.product_size.str.lower()
products["private_label"] = products.brand.eq("Private Label")

print(products[products.upc.isin(tx.upc)].groupby(["category4", "cat_name"]).size().rename("products").to_string(), "\n")
print("products with no sales:", products.loc[~products.upc.isin(tx.upc), "description"].tolist())

# A real-world trap: the store table lists 2 stores twice, once as "Mainstream" and once as "Upscale".
# Joining on it as-is would silently double those stores' sales. Always check a lookup table's key
# is unique before you join. We can't tell which tier label is right, so those 2 stores get no tier
# (they're left out of the tier comparison in Q9 only) and we keep one row per store.
dupes = stores[stores.store_num.duplicated(keep=False)]
print("stores listed twice:"); print(dupes[["store_num", "store_name", "seg_value_name"]].to_string(index=False))
stores.loc[stores.store_num.isin(dupes.store_num), "seg_value_name"] = np.nan
stores = stores.drop_duplicates("store_num")
assert stores.store_num.is_unique and products.upc.is_unique
print(f"unique stores: {len(stores)} (of which {tx.store_num.nunique()} have sales)")

df = (tx.merge(products[["upc", "product", "brand", "cat_name", "category4", "private_label"]], on="upc")
        .merge(stores[["store_num", "address_state_prov_code", "seg_value_name", "msa_code"]], on="store_num"))
df["region"] = np.where(df.address_state_prov_code.eq("TX"), "Texas", "Midwest")
df["tier"] = df.seg_value_name.str.title()
assert len(df) == len(tx), "a join changed the row count"
print(stores.groupby(["address_state_prov_code", "seg_value_name"]).size().unstack(fill_value=0))



########################################################################################
# Step 3 — Clean the data (the user guide's outlier checks)
########################################################################################

df["units_per_visit"] = df.units / df.visits
df["visits_per_hh"] = df.visits / df.hhs
ratio = df.price / df.base_price
checks = {
    "units per visit > 5": df.units_per_visit > 5,
    "visits per household > 3": df.visits_per_hh > 3,
    "zero units": df.units <= 0,
    "missing price or base price": df.price.isna() | df.base_price.isna(),
    "price < 30% or > 150% of base": (ratio < 0.3) | (ratio > 1.5),
}
flag = pd.Series(False, index=df.index)
for name, mask in checks.items():
    print(f"{name:32s} {mask.sum():>5,} rows")
    flag |= mask
print(f"\nTotal removed: {flag.sum():,} of {len(df):,} rows ({flag.mean():.2%})")
df = df[~flag].copy()

# helper columns used everywhere below
df["disc"] = (1 - df.price / df.base_price).clip(lower=0)
df["promo"] = np.select(
    [(df.feature == 1) & (df.display == 1), df.feature == 1, df.display == 1, df.tpr_only == 1],
    ["Ad + display", "Ad (circular) only", "Display only", "Price cut only"], "No promotion")
df["log_units"], df["log_price"] = np.log(df.units), np.log(df.price)
df["month"], df["year"] = df.week_end_date.dt.month, df.week_end_date.dt.year



########################################################################################
# Step 4 — Build the baseline (needed for every promotion question)
########################################################################################

normal_week = (df.feature == 0) & (df.display == 0) & (df.tpr_only == 0) & (df.disc < 0.05)
base = (df[normal_week].groupby(["store_num", "upc"]).units
          .agg(baseline="median", normal_weeks="size"))
df = df.join(base, on=["store_num", "upc"])
df = df[df.normal_weeks >= 10].copy()   # need at least 10 normal weeks to trust a baseline
df["lift"] = df.units / df.baseline

def lift(g):
    return g.units.sum() / g.baseline.sum()

print(f"rows used from here on: {len(df):,}")

CAT4_ORDER = ["Pretzels", "Cold cereal", "Frozen pizza", "Mouthwash"]
CAT_ORDER = ["Pretzels", "Cereal: Kids", "Cereal: Family", "Cereal: Adult", "Frozen pizza",
             "Mouthwash: Antiseptic", "Mouthwash: Rinses & sprays"]
# Subcategories share their category's color in lighter / darker shades, so they still read as one category.
COLORS = {"Pretzels": "#257de0",
          "Cereal: Kids": "#f9a46e", "Cereal: Family": "#f47230", "Cereal: Adult": "#b5461a",
          "Frozen pizza": "#00b894",
          "Mouthwash: Antiseptic": "#b07a00", "Mouthwash: Rinses & sprays": "#f5be2e"}
PARENT = {"Pretzels": "Pretzels", "Cereal: Kids": "Cold cereal", "Cereal: Family": "Cold cereal", "Cereal: Adult": "Cold cereal",
          "Frozen pizza": "Frozen pizza", "Mouthwash: Antiseptic": "Mouthwash", "Mouthwash: Rinses & sprays": "Mouthwash"}
SHORT = {c: c.split(": ")[-1] for c in CAT_ORDER}            # "Kids", "Antiseptic", ... for small-multiple panels
WRAP = {c: c.replace(": ", "\n") for c in CAT_ORDER}          # two-line axis labels
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 12,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "legend.frameon": False,
})

def save(fig, name):
    fig.savefig(CHARTS / f"{name}.png", bbox_inches="tight", facecolor="white")



########################################################################################
# Q1 — What is the range of prices offered on products?
########################################################################################

q1 = (df.groupby(["cat_name", "product"]).price
        .agg(low="min", p5=lambda s: s.quantile(.05), typical="median", p95=lambda s: s.quantile(.95), high="max")
        .reset_index())
q1["usual_swing_%"] = (1 - q1.p5 / q1.p95) * 100
print(df.groupby("cat_name").price.describe(percentiles=[.05, .5, .95])[["min", "5%", "50%", "95%", "max"]])
q1.sort_values(["cat_name", "typical"]).to_csv(OUT / "q1_price_ranges.csv", index=False)

q1 = q1.merge(products[["product", "private_label"]], on="product")
groups = [(False, "Big brands"), (True, "Private label (store brand)")]
sizes = [int((q1.private_label == pl).sum()) for pl, _ in groups]
fig, axes = plt.subplots(2, 1, figsize=(8, 14), sharex=True, gridspec_kw={"height_ratios": sizes, "hspace": .08})
for ax, (pl, label), n in zip(axes, groups, sizes):
    plot = (q1[q1.private_label == pl].assign(c=lambda t: t.cat_name.map(CAT_ORDER.index))
              .sort_values(["c", "typical"], ascending=[False, True]).reset_index(drop=True))
    for i, r in plot.iterrows():
        ax.plot([r.p5, r.p95], [i, i], color=COLORS[r.cat_name], lw=4, solid_capstyle="round", alpha=.55)
        ax.plot(r.typical, i, "o", color=COLORS[r.cat_name], ms=6, mec="white", mew=1.2)
    ax.set_yticks(range(len(plot)), plot["product"], fontsize=8)
    ax.set_ylim(-.8, len(plot) - .2)
    ax.set_title(f"{label} — {n} products", fontsize=10.5, pad=6)
    ax.grid(axis="y", visible=False)
axes[0].set_title(f"{groups[0][1]} — {sizes[0]} products", fontsize=10.5, pad=6)
fig.suptitle("Q1. Price range by product", x=.125, y=.915, ha="left", fontsize=12, fontweight="bold")
axes[1].xaxis.set_major_formatter(StrMethodFormatter("${x:,.2f}"))
axes[1].set_xlabel("Shelf price (USD) — bar = 5th to 95th percentile, dot = median")
fig.legend(handles=[plt.Line2D([], [], color=COLORS[c], lw=4, label=c) for c in CAT_ORDER], loc="upper center",
           bbox_to_anchor=(.5, .06), ncol=4, fontsize=8.5)
save(fig, "01_price_ranges"); plt.close(fig)
print(q1.sort_values("usual_swing_%", ascending=False).head(8))



########################################################################################
# Q2 — Are there price thresholds that, if crossed, drive big differences in sales?
########################################################################################

pure = df[(df.feature == 0) & (df.display == 0)].copy()
bins = [-0.001, .05, .10, .15, .20, .25, .30, .40, 1]
labels = ["0–5%", "5–10%", "10–15%", "15–20%", "20–25%", "25–30%", "30–40%", "40%+"]
pure["depth"] = pd.cut(pure.disc, bins, labels=labels)
q2 = pure.groupby(["depth", "cat_name"], observed=True).apply(lift).unstack()[CAT_ORDER]
q2_n = pure.groupby(["depth", "cat_name"], observed=True).size().unstack()[CAT_ORDER]
print("Lift by discount depth (price-only weeks):"); print(q2)
print("\nRows per cell (5–10% is almost never used, and cells under 100 rows are hidden from the chart):"); print(q2_n)
q2.to_csv(OUT / "q2_lift_by_discount_depth.csv")

show = q2.where(q2_n >= 100).drop(index="5–10%")       # hide cells with under 100 store-weeks
fig, axes = plt.subplots(1, 4, figsize=(13, 4), sharey=True)
for ax, cat4 in zip(axes, CAT4_ORDER):
    segs = [c for c in CAT_ORDER if PARENT[c] == cat4]
    for c in segs:
        ax.plot(range(len(show)), show[c], color=COLORS[c], lw=2, marker="o", ms=5, mec="white", label=SHORT[c])
    ax.axhline(1, color=INK2, lw=1, ls=":")
    ax.set_xticks(range(len(show)), show.index, rotation=45, ha="right", fontsize=8)
    ax.set_title(cat4, fontsize=11)
    if len(segs) > 1:
        ax.legend(loc="upper left", fontsize=8.5)
axes[0].set_ylabel("Lift (1.0 = normal week)")
fig.supxlabel("Discount depth (price-only weeks, no ad or display; points with under 100 store-weeks hidden)", fontsize=10, color=INK2, y=-.1)
fig.suptitle("Q2. How lift grows with discount depth", x=.07, ha="left", fontweight="bold", fontsize=12, y=1.02)
save(fig, "02_discount_depth"); plt.close(fig)

def price_points(product, step=0.25, min_rows=100):
    x = pure[pure["product"] == product].copy()
    x["price_step"] = np.floor(x.price / step) * step
    out = x.groupby("price_step").apply(lambda g: pd.Series({"lift": lift(g), "rows": len(g)}))
    return out[out.rows >= min_rows]

examples = ["Kellogg's Froot Loops 12.2 oz", "DiGiorno Pepp Pizza 28.3 oz", "General Mills Honey Nut Cheerios 12.25 oz"]
for p in examples:
    print(p); print(price_points(p).T.round(2)); print()



########################################################################################
# Q3 — What is the price elasticity of each product? What happens to units if price changes by X%?
########################################################################################

FORMULA = "log_units ~ log_price + feature + display + C(store_num) + C(month) + C(year)"

def fit_elasticity(data, formula=FORMULA):
    m = smf.ols(formula, data=data).fit()
    return m.params["log_price"], m.bse["log_price"], m

rows = []
for (upc, prod, cat, pl), g in df.groupby(["upc", "product", "cat_name", "private_label"]):
    e, se, m = fit_elasticity(g)
    rows.append(dict(upc=upc, product=prod, cat_name=cat, private_label=pl, elasticity=e, ci_low=e - 1.96 * se,
                     ci_high=e + 1.96 * se, weekly_units=g.units.mean(), avg_price=g.price.mean(),
                     dollar_sales=g.spend.sum(), r2=m.rsquared))
elas = pd.DataFrame(rows).sort_values("elasticity")

for pct in (-10, -5, 5, 10):
    elas[f"units_if_price_{pct:+d}%"] = ((1 + pct / 100) ** elas.elasticity - 1) * 100
    elas[f"revenue_if_price_{pct:+d}%"] = ((1 + pct / 100) ** (1 + elas.elasticity) - 1) * 100
elas.to_csv(OUT / "q3_elasticity_by_product.csv", index=False)

print(elas.groupby("cat_name").elasticity.describe()[["count", "min", "50%", "max"]].loc[CAT_ORDER])
print(elas[["product", "elasticity", "ci_low", "ci_high", "units_if_price_-10%", "units_if_price_+10%"]].round(2))

fig, ax = plt.subplots(figsize=(8, 12))
plot = elas.sort_values("elasticity", ascending=False).reset_index(drop=True)
ax.barh(range(len(plot)), plot.elasticity, color=plot.cat_name.map(COLORS), height=.7, edgecolor="white", linewidth=1)
ax.errorbar(plot.elasticity, range(len(plot)), xerr=[plot.elasticity - plot.ci_low, plot.ci_high - plot.elasticity],
            fmt="none", ecolor=INK2, elinewidth=.8, capsize=0)
ax.axvline(-1, color=INK2, lw=1, ls=":")
ax.text(-1, len(plot) + .2, "← elastic   |   inelastic →", ha="center", va="bottom", fontsize=8, color=INK2)
ax.set_ylim(-.8, len(plot) + 1.2)
ax.set_yticks(range(len(plot)), plot["product"], fontsize=8)
ax.set_xlabel("Price elasticity (thin line = 95% confidence interval)")
ax.set_title("Q3. Price elasticity by product")
ax.grid(axis="y", visible=False)
ax.legend(handles=[Patch(color=COLORS[c], label=c) for c in CAT_ORDER], loc="lower left", fontsize=8.5)
save(fig, "03_elasticity_by_product"); plt.close(fig)



########################################################################################
# Q3b — Elasticity by category: big brands vs. private label
########################################################################################

import statsmodels.api as sm

def pooled_elasticity(g):
    X = pd.concat([g[["log_price", "feature", "display"]].astype(float),
                   pd.get_dummies(g.month, prefix="m", drop_first=True, dtype=float),
                   pd.get_dummies(g.year, prefix="y", drop_first=True, dtype=float)], axis=1)
    y = g.log_units
    keys = [g.store_num, g.upc]
    X_dm = X - X.groupby(keys).transform("mean")      # remove each store × product's own average
    y_dm = y - y.groupby(keys).transform("mean")
    m = sm.OLS(y_dm, X_dm).fit(cov_type="cluster", cov_kwds={"groups": g.store_num})
    e, se = m.params["log_price"], m.bse["log_price"]
    return pd.Series({"elasticity": e, "ci_low": e - 1.96 * se, "ci_high": e + 1.96 * se,
                      "products": g.upc.nunique(), "store_weeks": len(g),
                      "units_if_price_-10%": (0.9 ** e - 1) * 100})

df["brand_type"] = np.where(df.private_label, "Private label", "Big brands")
BT = ["Big brands", "Private label"]
cat_bt = df.groupby(["cat_name", "brand_type"]).apply(pooled_elasticity)
cat_bt = cat_bt.reindex(pd.MultiIndex.from_product([CAT_ORDER, BT]))
cat_bt.to_csv(OUT / "q3b_elasticity_by_category_brand_type.csv")
print(cat_bt.round(2))

pal = {"Big brands": "#257de0", "Private label": "#f47230"}
row_order = ["Frozen pizza", "Mouthwash: Antiseptic", "Mouthwash: Rinses & sprays",
             "Cereal: Kids", "Cereal: Family", "Cereal: Adult", "Pretzels"]    # top to bottom
breakeven = (0.9 ** -1 - 1) * 100                                             # +11.1%: revenue stays flat

fig, ax = plt.subplots(figsize=(8.5, 6))
ax.axvspan(0, breakeven, color="#f2f2f2", zorder=0)
ax.text(breakeven / 2, len(row_order) - .45, "Revenue falls\n(gain < 11%)", ha="center", va="bottom", fontsize=8, color=INK2)
ax.text(27, len(row_order) - .45, "Revenue rises\n(the extra units more than pay for the discount)", ha="center", va="bottom",
        fontsize=8, color=INK2)
for i, c in enumerate(row_order[::-1]):
    b = cat_bt.loc[(c, "Big brands"), "units_if_price_-10%"]
    p = cat_bt.loc[(c, "Private label"), "units_if_price_-10%"]
    ax.scatter(b, i, s=120, color=pal["Big brands"], edgecolor="white", linewidth=2, zorder=3)
    ax.text(b, i - .2, f"+{b:.0f}%", ha="center", va="top", fontsize=9, color=INK, fontweight="bold")
    if np.isnan(p):                                   # no store-brand product in this subcategory
        ax.text(b + 1.2, i, "no store brand", va="center", fontsize=8, color=INK2, style="italic")
        continue
    ax.plot([b, p], [i, i], color="#c8c8c8", lw=3, solid_capstyle="round", zorder=1)
    ax.scatter(p, i, s=120, color=pal["Private label"], edgecolor="white", linewidth=2, zorder=3)
    ax.text(p, i + .2, f"+{p:.0f}%", ha="center", va="bottom", fontsize=9, color=INK)
ax.set_yticks(range(len(row_order)), row_order[::-1], fontsize=10.5)
ax.tick_params(axis="y", length=0)
ax.spines["left"].set_visible(False)
ax.set_xlim(0, 42)
ax.set_ylim(-.6, len(row_order) + .35)
ax.xaxis.set_major_formatter(StrMethodFormatter("+{x:.0f}%"))
ax.grid(axis="y", visible=False)
ax.set_xlabel("% more units sold after a 10% price cut")
ax.set_title("How much does a 10% discount boost sales? Big brands vs. store brand", pad=26)
ax.legend(handles=[plt.Line2D([], [], marker="o", ls="", ms=10, color=pal[bt], label=bt) for bt in pal],
          loc="upper left", bbox_to_anchor=(0, -.17), ncol=2)
save(fig, "04_discount_boost_brand_vs_store"); plt.close(fig)



########################################################################################
# Q4 — How are sales affected by changing price gaps between items?
########################################################################################

pl_flag = df.private_label.map({True: "PL", False: "BR"})
sw = (df.assign(side=pl_flag, idx=(df.price / df.base_price).clip(upper=1), promo_any=((df.feature + df.display) > 0).astype(float))
        .groupby(["store_num", "week_end_date", "cat_name", "side"])
        .agg(units=("units", "sum"), idx=("idx", "mean"), promo=("promo_any", "mean"))
        .unstack("side"))
sw.columns = [f"{a}_{b}" for a, b in sw.columns]
sw = sw.dropna().reset_index()
sw["month"], sw["year"] = sw.week_end_date.dt.month, sw.week_end_date.dt.year
# gap = big-brand discount minus store-brand discount, in percentage points (positive = brands are on deeper discount)
sw["gap"] = (1 - sw.idx_BR) - (1 - sw.idx_PL)
# each side's sales vs. that store's normal (median) week for the category
sw["pl_index"] = sw.units_PL / sw.groupby(["store_num", "cat_name"]).units_PL.transform("median")
sw["br_index"] = sw.units_BR / sw.groupby(["store_num", "cat_name"]).units_BR.transform("median")
print(f"{len(sw):,} store-weeks where both big brands and the store brand were sold in the category")

GAP_BINS = [-1, -.10, -.02, .02, .10, .20, 1]
GAP_LABELS = ["Store brand\n10%+ deeper", "Store brand\n2–10% deeper", "About\nequal",
              "Brands\n2–10% deeper", "Brands\n10–20% deeper", "Brands\n20%+ deeper"]
sw["gap_bin"] = pd.cut(sw.gap, GAP_BINS, labels=GAP_LABELS)
PL_SEGS = [c for c in CAT_ORDER if c in set(sw.cat_name)]     # Kids cereal and Rinses & sprays have no store brand
print("segments with a store brand:", PL_SEGS)
gap_pl = sw.pivot_table(index="gap_bin", columns="cat_name", values="pl_index", aggfunc="mean", observed=False)[PL_SEGS]
gap_n = sw.pivot_table(index="gap_bin", columns="cat_name", values="pl_index", aggfunc="size", observed=False)[PL_SEGS]
gap_pl_shown = gap_pl.where(gap_n >= 200)          # hide cells with fewer than 200 store-weeks
gap_pl_shown.to_csv(OUT / "q4_store_brand_sales_by_price_gap.csv")
print("\nStore-brand sales vs. a normal week (1.00), by price gap (blank = under 200 store-weeks):")
print(gap_pl_shown.round(2))

xs = np.arange(len(GAP_LABELS))
fig, axes = plt.subplots(1, 4, figsize=(14, 4.4), sharey=True)
for ax, cat4 in zip(axes, CAT4_ORDER):
    ax.axvspan(2.5, len(GAP_LABELS) - .5, color="#f6f6f6", zorder=0)
    segs = [c for c in PL_SEGS if PARENT[c] == cat4]
    for c in segs:
        ax.plot(xs, gap_pl_shown[c].values, color=COLORS[c], lw=2.2, marker="o", ms=5, mec="white", zorder=3, label=SHORT[c])
    ax.axhline(1, color=INK2, lw=1, ls=":")
    ax.set_xticks(xs, ["Store\n10%+", "Store\n2–10%", "Equal", "Brand\n2–10%", "Brand\n10–20%", "Brand\n20%+"], fontsize=7.5)
    ax.set_xlim(-.5, len(GAP_LABELS) - .5)
    ax.set_title(cat4, fontsize=11)
    ax.grid(axis="x", visible=False)
    if len(segs) > 1:
        ax.legend(loc="upper right", fontsize=8.5)
missing = [SHORT[c] for c in CAT_ORDER if c not in PL_SEGS]
axes[1].text(.97, .62, f"No store brand in:\n{missing[0]}", transform=axes[1].transAxes, ha="right", fontsize=8, color=INK2, style="italic")
axes[3].text(.97, .62, f"No store brand in:\n{missing[1]}", transform=axes[3].transAxes, ha="right", fontsize=8, color=INK2, style="italic")
axes[0].set_ylim(.6, 2.5)
axes[0].set_yticks(np.arange(.8, 2.41, .2))
axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:.1f}×"))
axes[0].set_ylabel("Store-brand sales vs. a normal week")
fig.supxlabel("Which side has the deeper discount that week, and by how many points: Store = store brand deeper, Brand = big brands deeper (shaded)", fontsize=10, color=INK2, y=-.08)
fig.suptitle("Q4. Store-brand sales fall as big brands discount deeper", x=.07, ha="left", fontweight="bold", fontsize=12, y=1.02)
save(fig, "05_price_gap"); plt.close(fig)

def side_model(g, target):
    other = "BR" if target == "PL" else "PL"
    X = pd.concat([np.log(g[["idx_PL", "idx_BR"]]).set_axis(["log_price_PL", "log_price_BR"], axis=1),
                   g[["promo_PL", "promo_BR"]],
                   pd.get_dummies(g.month, prefix="m", drop_first=True, dtype=float),
                   pd.get_dummies(g.year, prefix="y", drop_first=True, dtype=float)], axis=1)
    y = np.log(g[f"units_{target}"])
    Xd, yd = X - X.groupby(g.store_num).transform("mean"), y - y.groupby(g.store_num).transform("mean")   # store fixed effects
    m = sm.OLS(yd, Xd).fit(cov_type="cluster", cov_kwds={"groups": g.store_num})
    e, se = m.params[f"log_price_{other}"], m.bse[f"log_price_{other}"]
    return pd.Series({"cross_elasticity": e, "ci_low": e - 1.96 * se, "ci_high": e + 1.96 * se,
                      "units_change_if_other_cuts_10%": (0.9 ** e - 1) * 100})

steal = pd.concat({
    "Big brands cut 10% → store-brand units": sw.groupby("cat_name").apply(side_model, target="PL"),
    "Store brand cuts 10% → big-brand units": sw.groupby("cat_name").apply(side_model, target="BR"),
}, names=["scenario"]).reset_index()
steal.to_csv(OUT / "q4_who_steals_from_whom.csv", index=False)
steal_tbl = steal.pivot(index="cat_name", columns="scenario", values="units_change_if_other_cuts_10%").loc[PL_SEGS]
print(steal_tbl.round(1))

fig, ax = plt.subplots(figsize=(8.5, 5))
scen = list(steal_tbl.columns)
pal2 = {scen[0]: "#257de0", scen[1]: "#f47230"}
rows = PL_SEGS[::-1]
h = .34
for j, sc in enumerate(scen):
    ys = np.arange(len(rows)) + (.5 - j) * h
    vals = steal_tbl.loc[rows, sc].values
    ax.barh(ys, vals, height=h, color=pal2[sc], edgecolor="white", linewidth=2, label=sc)
    for y_, v in zip(ys, vals):
        ax.text(v - .3 if v < 0 else v + .3, y_, f"{v:+.1f}%", va="center", ha="right" if v < 0 else "left", fontsize=9, color=INK)
ax.axvline(0, color=INK2, lw=1)
ax.set_yticks(range(len(rows)), rows, fontsize=10)
ax.tick_params(axis="y", length=0)
ax.set_xticks(range(-12, 5, 2))
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "0%" if v == 0 else f"{v:+.0f}%"))
ax.set_xlim(-13, 4)
ax.set_xlabel("Change in the other side's units")
ax.set_title("Q4. Who steals from whom when prices drop?")
ax.grid(axis="y", visible=False)
ax.legend(loc="upper left", bbox_to_anchor=(0, -.17), ncol=1)
save(fig, "06_who_steals"); plt.close(fig)

grp = df.groupby(["store_num", "week_end_date", "category4"]).price
n_items, total = grp.transform("count"), grp.transform("sum")
df["comp_price"] = np.where(n_items > 1, (total - df.price) / (n_items - 1).clip(lower=1), np.nan)
df["log_comp_price"] = np.log(df.comp_price)
cross = []
for (prod, cat, pl), g in df.dropna(subset=["log_comp_price"]).groupby(["product", "cat_name", "private_label"]):
    m = smf.ols(FORMULA.replace("log_price +", "log_price + log_comp_price +"), data=g).fit()
    cross.append(dict(product=prod, cat_name=cat, private_label=pl, cross_elasticity=m.params["log_comp_price"]))
cross = pd.DataFrame(cross)
cross.to_csv(OUT / "q4_cross_price_by_product.csv", index=False)
print(f"product-level cross-price elasticities saved for {len(cross)} products")



########################################################################################
# Q5 — What is the impact on sales of promotions, displays, and being in the circular?
########################################################################################

PROMO_ORDER = ["No promotion", "Price cut only", "Display only", "Ad (circular) only", "Ad + display"]
q5 = (df.groupby("promo").apply(lambda g: pd.Series({"lift": lift(g), "avg_discount_%": g.disc.mean() * 100,
                                                     "share_of_weeks_%": len(g) / len(df) * 100}))
        .loc[PROMO_ORDER])
q5_cat = df.groupby(["cat_name", "promo"]).apply(lift).unstack().loc[CAT_ORDER, PROMO_ORDER]
q5.to_csv(OUT / "q5_promo_lift.csv"); q5_cat.to_csv(OUT / "q5_promo_lift_by_category.csv")
print(q5); print(); print(q5_cat)

fig, ax = plt.subplots(figsize=(11, 4.6))
tactics = PROMO_ORDER[1:]
w = .8 / len(CAT_ORDER)
for j, c in enumerate(CAT_ORDER):
    xs = np.arange(len(tactics)) + (j - (len(CAT_ORDER) - 1) / 2) * w
    ax.bar(xs, q5_cat.loc[c, tactics], width=w, color=COLORS[c], edgecolor="white", linewidth=2, label=c)
ax.axhline(1, color=INK2, lw=1, ls=":")
ax.set_xticks(range(len(tactics)), tactics)
ax.set_ylabel("Lift (1.0 = normal week)")
ax.set_ylim(0, q5_cat[tactics].max().max() + .5)
ax.set_title("Q5. Sales lift by promotion type")
ax.grid(axis="x", visible=False)
ax.legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -.12), fontsize=8.5)
save(fig, "07_promo_lift"); plt.close(fig)



########################################################################################
# Where to advertise: the best tactic for each group
########################################################################################

q5_disc = (df.pivot_table(index="cat_name", columns="promo", values="disc", aggfunc="mean") * 100).loc[CAT_ORDER, tactics]
q5_weeks = df.pivot_table(index="cat_name", columns="promo", values="disc", aggfunc="size").loc[CAT_ORDER, tactics]
where = pd.concat({"lift": q5_cat[tactics], "avg discount %": q5_disc, "store-weeks used": q5_weeks}, axis=1)
where.to_csv(OUT / "q5_where_to_advertise.csv")
print(where.round(1))



########################################################################################
# Q6 — What is the impact of promotions on units per visit?
########################################################################################

q6 = df.groupby(["cat_name", "promo"]).apply(lambda g: g.units.sum() / g.visits.sum()).unstack().loc[CAT_ORDER, PROMO_ORDER]
q6_all = df.groupby("promo").apply(lambda g: g.units.sum() / g.visits.sum()).loc[PROMO_ORDER]
print(q6.round(3)); print(); print(q6_all.round(3))

# How much of the lift is more baskets vs bigger baskets?
# lift = (more baskets) × (more units per basket), so on a log scale the two shares add up to 100%.
upv_normal = q6_all["No promotion"]
decomp = pd.DataFrame({"total_lift": q5.lift, "units_per_visit": q6_all,
                       "basket_size_vs_normal_%": (q6_all / upv_normal - 1) * 100})
decomp["share_of_lift_from_more_shoppers_%"] = (1 - np.log(q6_all / upv_normal) / np.log(decomp.total_lift)) * 100
decomp.to_csv(OUT / "q6_units_per_visit.csv")
print(decomp)



########################################################################################
# Extra — Promotion lift by quarter: big brands vs. private label
########################################################################################

df["quarter"] = "Q" + df.week_end_date.dt.quarter.astype(str)
df["brand_type"] = np.where(df.private_label, "Private label", "Big brands")
df["on_promo"] = (df.feature + df.display + df.tpr_only) > 0

q_base = (df[~df.on_promo & (df.disc < 0.05)]
            .groupby(["store_num", "upc", "quarter"]).units.agg(q_baseline="median", q_normal_weeks="size"))
dq = df.join(q_base, on=["store_num", "upc", "quarter"])
dq = dq[(dq.q_normal_weeks >= 4) & dq.on_promo]

def lift_pct(g, base_col):
    return (g.units.sum() - g[base_col].sum()) / g[base_col].sum() * 100

BT = ["Big brands", "Private label"]
q_lift = dq.groupby(["quarter", "brand_type"]).apply(lift_pct, base_col="q_baseline").unstack()[BT]
q_n = dq.groupby(["quarter", "brand_type"]).size().unstack()[BT]
q_cat = dq.groupby(["cat_name", "brand_type"]).apply(lift_pct, base_col="q_baseline").unstack().loc[CAT_ORDER, BT]
q_lift.to_csv(OUT / "extra_lift_by_quarter_brand_type.csv")
print("Lift % vs. same-quarter normal weeks:"); print(q_lift.round(0))
print("\nPromo store-weeks behind each number:"); print(q_n)
print("\nLift % by category (all quarters):"); print(q_cat.round(0))

fig, ax = plt.subplots(figsize=(8, 4.4))
pal = {"Big brands": "#257de0", "Private label": "#f47230"}
w = .36
for j, bt in enumerate(BT):
    xs = np.arange(4) + (j - .5) * w
    ax.bar(xs, q_lift[bt], width=w, color=pal[bt], edgecolor="white", linewidth=2, label=bt)
    for x, v in zip(xs, q_lift[bt]):
        ax.text(x, v + 3, f"+{v:.0f}%", ha="center", fontsize=9, color=INK)
ax.set_xticks(range(4), ["Q1 (Jan–Mar)", "Q2 (Apr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Dec)"])
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
ax.set_ylabel("Lift % vs. same-quarter normal weeks")
ax.set_ylim(0, q_lift.max().max() * 1.18)
ax.set_title("Promotion lift by quarter: big brands vs. private label")
ax.grid(axis="x", visible=False)
ax.legend(loc="upper left", bbox_to_anchor=(0, -.1), ncol=2)
save(fig, "08_lift_by_quarter"); plt.close(fig)

d = df.sort_values(["store_num", "upc", "week_end_date"]).copy()
g = d.groupby(["store_num", "upc"])
d["is_normal"] = ~d.on_promo & (d.disc < 0.05)
for k in (1, 2):
    d[f"units_prev{k}"], d[f"normal_prev{k}"] = g.units.shift(k), g.is_normal.shift(k)
d["units_next"], d["promo_next"] = g.units.shift(-1), g.on_promo.shift(-1)
d["days_back2"] = (d.week_end_date - g.week_end_date.shift(2)).dt.days
d["days_next"] = (g.week_end_date.shift(-1) - d.week_end_date).dt.days

starts = d[d.on_promo & (d.normal_prev1 == True) & (d.normal_prev2 == True) & (d.days_back2 == 14)].copy()
starts["pre_units"] = (starts.units_prev1 + starts.units_prev2) / 2
pre_post = starts.groupby(["quarter", "brand_type"]).apply(
    lambda t: (t.units.sum() - t.pre_units.sum()) / t.pre_units.sum() * 100).unstack()[BT]

ends = d[d.on_promo & (d.promo_next == False) & (d.days_next == 7)].join(q_base, on=["store_num", "upc", "quarter"])
ends = ends.dropna(subset=["q_baseline"])
week_after = ends.groupby("brand_type").apply(
    lambda t: (t.units_next.sum() - t.q_baseline.sum()) / t.q_baseline.sum() * 100)[BT]
week_after_cat = ends.groupby(["cat_name", "brand_type"]).apply(
    lambda t: (t.units_next.sum() - t.q_baseline.sum()) / t.q_baseline.sum() * 100).unstack().loc[CAT_ORDER, BT]

compare = pd.concat({"vs. same-quarter baseline": q_lift, "vs. 2 weeks before": pre_post}, axis=1)
print("Lift % — two ways:"); print(compare.round(0))
print("\nWeek AFTER a promotion vs. a normal week (negative = dip from stocking up):"); print(week_after.round(1))
print(); print(week_after_cat.round(1))



########################################################################################
# Q8 & Q9 — How do the answers differ by geography and by store price tier?
########################################################################################

def elasticity_by(group_col):
    out = []
    for (prod, cat, level), g in df.groupby(["product", "cat_name", group_col]):
        if len(g) < 800 or g.price.nunique() < 5:      # skip thin slices
            continue
        e, se, _ = fit_elasticity(g)
        out.append(dict(product=prod, cat_name=cat, level=level, elasticity=e))
    out = pd.DataFrame(out)
    return out.groupby(["cat_name", "level"]).elasticity.median().unstack().loc[CAT_ORDER]

q8_elas = elasticity_by("region")
q9_elas = elasticity_by("tier")[["Value", "Mainstream", "Upscale"]]
q8_lift = df.groupby(["region", "promo"]).apply(lift).unstack()[PROMO_ORDER[1:]]
q9_lift = df.groupby(["tier", "promo"]).apply(lift).unstack().loc[["Value", "Mainstream", "Upscale"], PROMO_ORDER[1:]]
for name, t in [("Median elasticity by region", q8_elas), ("Median elasticity by tier", q9_elas),
                ("Lift by region", q8_lift), ("Lift by tier", q9_lift)]:
    print(name); print(t.round(2)); print()
print(pd.concat({"region": q8_elas, "tier": q9_elas}, axis=1).to_csv(OUT / "q8_q9_elasticity_by_region_tier.csv"))

# Shown as "% more units from a 10% price cut", the same scale as Q3b: (0.9 ^ elasticity − 1) × 100
to_pct = lambda e: (0.9 ** e - 1) * 100
rows = CAT_ORDER[::-1]
fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
for ax, table, title, cols, pal in [
        (axes[0], q8_elas, "Q8. By region", ["Midwest", "Texas"], ["#257de0", "#f47230"]),
        (axes[1], q9_elas, "Q9. By store tier", ["Value", "Mainstream", "Upscale"], ["#9cc3f0", "#257de0", "#123f73"])]:
    pct = to_pct(table.loc[rows, cols])
    for i, c in enumerate(rows):
        ax.plot([pct.loc[c].min(), pct.loc[c].max()], [i, i], color="#d0d0d0", lw=2.5, zorder=1)
    for col, color in zip(cols, pal):
        ax.scatter(pct[col], range(len(rows)), s=90, color=color, edgecolor="white", linewidth=1.5, zorder=3, label=col)
    ax.set_title(title)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(StrMethodFormatter("+{x:.0f}%"))
    ax.set_xlabel("% more units from a 10% price cut")
    ax.legend(loc="upper left", bbox_to_anchor=(0, -.13), ncol=len(cols))
axes[0].set_yticks(range(len(rows)), rows)
axes[0].tick_params(axis="y", length=0)
save(fig, "09_region_and_tier"); plt.close(fig)



########################################################################################
# Q10 & Q11 — As the retailer, which prices would you cut to grow sales, and which would you raise to grow profit?
########################################################################################

rec = elas.merge(cross[["product", "cross_elasticity"]], on="product", how="left")
rec["action"] = np.select([rec.ci_high < -1.5, rec.ci_low > -1], ["Cut price (grow sales)", "Raise price (grow profit)"], "Hold / test")
cols = ["product", "cat_name", "elasticity", "cross_elasticity", "units_if_price_-10%", "revenue_if_price_-10%",
        "units_if_price_+10%", "revenue_if_price_+10%"]
cut = rec[rec.action.str.startswith("Cut")].sort_values("revenue_if_price_-10%", ascending=False)[cols]
raise_ = rec[rec.action.str.startswith("Raise")].sort_values("revenue_if_price_+10%", ascending=False)[cols]
rec.to_csv(OUT / "q10_q11_pricing_recommendations.csv", index=False)
print(rec.action.value_counts()); print("\nQ10 — candidates to CUT price:")
print(cut.round(2))
print("Q11 — candidates to RAISE price:")
print(raise_.round(2))
