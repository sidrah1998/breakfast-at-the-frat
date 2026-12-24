# Pricing & Promotion Analysis — *Breakfast at the Frat* ; not at Tiffany's.

## What I wanted to find out

I wanted to understand how price, promotions and data from Nielsen move grocery sales and how we can best leverage it to make strategic decisions. Using three years of weekly sales from a grocery chain, I set out to answer three questions:

- **Which prices should the store cut, and which could it raise?**
- **Which promotions actually work:** a price cut, a display, or an ad in the weekly flyer?
- **How do big brands and the store's own brand compete** when one of them goes on sale?

I worked through the 11 questions in dunnhumby's (Thank you dunhumby) user guide for this dataset, and added a few of my own along the way.

## The data

dunnhumby's free *Breakfast at the Frat* dataset: weekly sales for 55 products in 77 stores over 156 weeks (2009–2011), about 525,000 rows. Each row is one product in one store in one week, with units sold, dollars, shelf price, regular price, and whether the product was in the weekly ad, on a display, or on a shelf-tag price cut.

The products come from 4 categories. I split cereal and mouthwash into their subcategories because they behave very differently, which gave me 7 groups:

**Pretzels** · **Cereal** (Kids, Family, Adult) · **Frozen pizza** · **Mouthwash** (Antiseptic, Rinses & sprays)

## How I did it, step by step

**1. Joined and checked the data.** The sales, product and store tables come separately, so I joined them. While doing that I found two stores listed twice with different price tiers, which would have double-counted their sales, and three products that never sold. I fixed both before going further.

**2. Cleaned out bad data and removed nulls.** I removed 669 rows (0.13%) that couldn't be right, such as 13 bags of pretzels in one basket or a pizza priced at one cent.

**3. Worked out a "normal week" for every product in every store.** I took the median sales in weeks with no promotion and no discount. Every promotion is then measured against that normal week, so a small store and a big store are compared fairly.

**4. Measured promotion lift.** For every promotion I compared sales with the normal week:

`Lift % = (Promo-week units − Normal-week units) ÷ Normal-week units × 100`

The textbook version of this formula uses conversion rates, but this data only records purchases. It doesn't show how many shoppers saw a product and didn't buy, so I used units sold instead, with normal weeks as the comparison.

**5. Measured price sensitivity (elasticity).** For each product I ran a regression of sales on price, controlling for ads, displays, the store, the month and the year. That isolates the effect of price alone. The result tells me how much sales change for a 1% change in price.

**6. Compared big brands with the store brand.** I ran the same kind of model for each group, separately for big brands and the store brand, to see whose shoppers react more to price.

**7. Looked at price gaps.** Every week I measured which side had the deeper discount, the big brands or the store brand, and how that changed each side's sales.

**8. Split everything by region and store type.** I compared Midwest stores with Texas stores, and value stores with mainstream and upscale stores.

**9. Designed the charts so the results are easy to read.**
- **Color by subcategory:** each category has its own color, and its subcategories use lighter and darker shades of it (light, medium and dark orange for kids', family and adult cereal; dark and light gold for antiseptic mouthwash and rinses & sprays). That way you can tell the subcategories apart and still see at a glance which category they belong to.
- **Picking the right chart for each question:** a dumbbell chart to compare big brands with the store brand side by side; one small panel per category when there were too many lines for one chart; and a ranged bar for each product's price range.
- **Showing results in plain terms:** instead of raw elasticity numbers like −2.96, I show "% more units sold after a 10% price cut," and I shade the zone where a discount loses revenue.
- **Keeping it honest:** I hid data points based on fewer than 100 store-weeks, and labelled groups that have no store brand instead of leaving gaps.

**10. Turned the results into recommendations:** where to advertise, which prices to cut and which to raise.

# Findings

The biggest thing I noticed is that pizza is very price sensitive. For a discount 30% off, it was selling almost 3x times what it normally does. Kids cereal was also the next most price sensitive with selling x amount at 30% discount

how shoppers find out about the deal matters more than how big the discount is. Take two promotions with the same ~22% discount:
In the store's weekly flyer: A product generally sold 2.9 times as in a normal week.
Only sale sticker on the shelf: sold 1.3 times as it would in a normal week.

I was also curious since I'd been hearing about hoarding and bulking , if promotions make customers stock up. While it may be the case in other industries, within this dataset it looks like customers mostly don't stock up in large amounts of food and groceries. Nearly all the extra sales came from more or other customers buying. Not from bulk purchases.

Which makes sense if you think about storage and refridgreator space.

Additionally,

When the big pizza brands went on sale, the store brand pizza lost about 10% of its sales. It didn't go the other way. A store brand sale barely affected the big brands.
The cheap pretzels and the 12 oz Cheerios hardly respond to price at all, so the store could probably raise those a little.
Splitting cereal into kids, family and adult was worth it. Store brand shoppers in family cereal turned out to be more price sensitive than people buying the big brands, and adult cereal was the opposite. I would have missed that looking at cereal as one category.
Midwest stores were more price sensitive than the Texas stores. The weekly ad also worked better in the Midwest, while displays did better in Texas.

## Where I would advertise

| Group | What I'd do | Why |
|---|---|---|
| **Cereal: Kids** | Top priority for the flyer: **ad + display** | Strongest response in the store: 5.4× with ad + display, 4.1× with an ad alone, 3.2× from a display alone |
| **Cereal: Family** | **Ad + display together** | Either one alone gives 2.3–2.6×; together they reach 4.2× |
| **Frozen pizza** | **Displays first**, ad + display for big weeks | A display gives 2.7× at only ~15% off; the ad gives 2.95× but needs ~23% off |
| **Mouthwash: Rinses & sprays** | **Ad + display** | 4.2×, yet the store ran it in only 414 store-weeks: the biggest missed opportunity |
| **Mouthwash: Antiseptic** | **The flyer ad**, not shelf-tag cuts | A shelf-tag cut at ~28% off gives 1.6×; the same discount in the ad gives 2.8× |
| **Pretzels** | **Displays** for cheap volume; drop plain price cuts | A display gives 1.4× at ~7% off; shelf-tag cuts give 1.2× at ~20% off |
| **Cereal: Adult** | Low priority for ad space; use displays | Weakest response of the cereals (2.9× for ad + display); a display gets 1.7× at ~13% off |

## Which prices I would change

**Cut prices on frozen pizza to grow sales.** All 12 pizzas qualify: a 10% cut sells 31–42% more units and brings in 18–28% more revenue. I'd start with the ones that don't just steal from other pizzas: DiGiorno Three Meat, Newman's Own Pepperoni and Freschetta Brick Oven. Froot Loops reacts just as strongly, but a lot of its extra sales would come out of other cereals.

**Raise prices where shoppers barely react, to grow profit:** Shurgd pretzels, store-brand pretzels, 12 oz Cheerios, Colgate Wisp and store-brand 1.5 L mouthwash. A 10% increase loses only 2–6% of units and adds 3–8% revenue. Profit grows even more, because each unit costs the same to stock.

**Protect the gap between big brands and the store brand.** Deep big-brand promotions pull sales away from the store brand, especially in pizza, family cereal and antiseptic mouthwash. Stores usually earn more on their own brand.

## Answers to each question

### Q1 — What is the range of prices on each product?

- Frozen pizza is the most expensive category (typical price $5.49, usually between $3.21 and $7.29). Mouthwash is next (rinses & sprays $4.29, antiseptic $3.99), then cereal (adult $3.06, family $2.74, kids $2.59) and pretzels ($2.39).
- The store brand is the cheapest product wherever it exists, often by half: store-brand pretzels cost around $1.25 vs. about $2.90 for Rold Gold and Snyder's, and store-brand pizza around $3.35 vs. about $6.30 for DiGiorno. Kids' cereal and rinses & sprays have no store brand.
- The products with the widest price swings are the most heavily promoted: store-brand 500 ml mouthwash (its price varies by 63%), Colgate Wisp (50%), Quaker Life (47%) and 18 oz Cheerios (45%).

**Figure 1 — Price range by product: big brands vs. store brand**

![Figure 1](charts/01_price_ranges.png)

### Q2 — Are there price points that, once crossed, change sales a lot?

- Discounts under 10% did nothing. Sales only start to rise at 10–15% off.
- Frozen pizza has a clear 30%-off threshold: sales go from 1.55× normal at 20–25% off to 1.96× at 25–30% off and 2.83× at 30–40% off.
- Kids' cereal keeps paying the deeper the discount: 1.47× at 15–20% off, 1.93× at 20–25% and 2.52× at 40%+. Family cereal climbs slowly (1.13× to 1.52×), and adult cereal tops out around 1.5× at 25–30% off.
- Rinses & sprays jump to 2.53× at 25–30% off; antiseptic mouthwash peaks at 1.79× and going deeper adds little.
- Pretzels peak at 15–20% off (1.25×) and sell *less* at deeper discounts, so any pretzel discount past 20% is wasted money.
- Exact price points matter too: Froot Loops jumps from 1.11× to 1.80× once it drops below $2.75, and DiGiorno pepperoni from 1.16× to 1.53× once it drops under $6.00.

**Figure 2 — Lift by discount depth**

![Figure 2](charts/02_discount_depth.png)

### Q3 — How price-sensitive is each product, and what happens to sales if the price changes?

- Frozen pizza is by far the most price-sensitive: every pizza's elasticity falls between −2.6 and −3.4 (median −2.70).
- Kids' cereal is next: all five fall between −1.81 and −2.97 (median −2.16). Froot Loops sells 37% more after a 10% price cut.
- Family and adult cereal are in the middle (both median −1.54). Family cereal has the widest spread, from Quaker Life (−2.17) to 12 oz Cheerios (−0.23).
- Mouthwash reacts less: antiseptic median −1.22 (Listerine about −1.8 to −2.0, ACT and store brand −0.7 to −1.1); rinses & sprays −1.06.
- The cheapest pretzels barely react to price at all (store brand −0.6 to −0.7, Shurgd −0.25 to −0.44).
- To predict any price change: `new units = old units × (1 + price change %) ^ elasticity`.

**Figure 3 — Price elasticity by product**

![Figure 3](charts/03_elasticity_by_product.png)

### Q3b — Do big-brand or store-brand shoppers react more to price?

| Group | Big brands | Store brand | A 10% price cut adds… |
|---|:---:|:---:|:---:|
| Pretzels | −1.37 | **−0.63** | +16% vs. +7% |
| Cereal: Kids | −2.12 | *none* | +25% |
| Cereal: Family | −1.24 | **−1.58** | +14% vs. +18% |
| Cereal: Adult | −1.70 | −1.19 | +20% vs. +13% |
| Frozen pizza | **−2.96** | −2.64 | +37% vs. +32% |
| Mouthwash: Antiseptic | −1.81 | **−1.05** | +21% vs. +12% |
| Mouthwash: Rinses & sprays | −1.52 | *none* | +17% |

- Splitting cereal changed the answer. For cereal as a whole the two looked the same, but family-cereal store-brand shoppers are *more* price-sensitive, and adult-cereal ones less.
- Store-brand pretzels (−0.63) are the only group where a discount doesn't pay for itself, which is why I'd raise their price.
- Two cautions: the pizza difference is the least certain, and adult cereal is based on only 3 products.

**Figure 4 — How much a 10% discount boosts sales: big brands vs. store brand**

![Figure 4](charts/04_discount_boost_brand_vs_store.png)

### Q4 — How do price gaps between products affect sales?

- Store-brand sales follow the gap to the big brands. Store-brand pizza sells 2.25× normal when it has the deeper discount (by 10% or more), and only 0.80× when the big brands are 20%+ deeper. Antiseptic mouthwash (1.56× → 0.86×), pretzels (1.41× → 0.98×) and family cereal (1.21× → 0.85×) show the same pattern.
- The stealing mostly goes one way. A 10% big-brand price cut takes 10.6% of the store brand's sales in pizza, 5.6% in family cereal, 4.3% in antiseptic mouthwash and 2.3% in pretzels. A 10% store-brand cut barely moves the big brands (+1.6% to −2.0%).
- Adult cereal is the exception: a store-brand Raisin Bran deal takes 9.4% of the Post adult cereals' sales. It's a single product, so I'd test this before acting on it.

**Figure 5 — Store-brand sales vs. the price gap to big brands**

![Figure 5](charts/05_price_gap.png)

**Figure 6 — Who takes sales from whom when prices drop**

![Figure 6](charts/06_who_steals.png)

### Q5 — How much do promotions, displays and the weekly flyer help?

- Ad + display is the strongest combination: 4.3× normal sales at about 25% off. An ad alone gives 2.9×, a display alone 1.8×, and a shelf-tag price cut alone 1.3×.
- Being seen drives most of the lift. A price cut and an ad come with about the same discount, yet the ad sells more than twice as much.
- Kids' cereal responds most to every kind of promotion (5.4× for ad + display). Adult cereal (2.9×) and pretzels (2.7×) respond least.
- Rinses & sprays respond more than antiseptic mouthwash (4.2× vs. 3.5×) and get the biggest lift of any group from a price cut alone (1.84×).

**Figure 7 — Sales lift by promotion type**

![Figure 7](charts/07_promo_lift.png)

### Q6 — Do promotions make people buy more per trip?
- Only a little: 1.11 units per shopping trip normally vs. 1.15–1.22 on promotion.
- So 91–94% of the extra sales from ads and displays come from more people buying, not from the same people stocking up.
- Plain price cuts lead to the most stocking up, especially in pretzels (1.28 units per trip vs. 1.15). Family cereal shows the most stocking up on big promotions (1.31 vs. 1.09).

### Extra — Does promotion lift change by quarter, for big brands vs. the store brand?

- Big-brand promotions lift sales 3–4 times more than store-brand promotions in every quarter (+142% to +160% vs. +39% to +57%).
- Big brands do best in Q3 (back-to-school); the store brand does best in Q1 and fades through the year.
- The gap comes mostly from cereal and pizza. Kids' cereal, which has no store brand, gets the biggest big-brand lift of all (+282%). In antiseptic mouthwash the store brand actually lifts more (+98% vs. +79%).
- I also checked the week after each promotion. Sales stay 5–10% above normal, so shoppers aren't stocking up and then skipping a week. The only small dip is in adult cereal (−1.9% for big brands).
- I measured each quarter against its own normal weeks, so seasonal demand (like pizza during football season) isn't counted as promotion lift.

**Figure 8 — Promotion lift by quarter: big brands vs. store brand**

![Figure 8](charts/08_lift_by_quarter.png)

### Q8 & Q9 — Do the results differ by region and by type of store?

- Midwest shoppers are more price-sensitive than Texas shoppers in 6 of the 7 groups, most of all in pizza (−3.17 vs. −2.17) and adult cereal (−2.32 vs. −1.05). Family cereal is the exception.
- The weekly flyer works better in the Midwest (3.3× vs. 2.5×), and displays work better in Texas (2.0× vs. 1.7×). I'd lean on the flyer in Cincinnati and on displays in Houston and Dallas.
- Store type only changes price sensitivity in some cereals: shoppers in value stores are more price-sensitive than in upscale stores for kids' cereal (−2.39 vs. −1.77) and family cereal (−1.65 vs. −1.25).
- Store type does change how well promotions work: value stores get 4.6× from ad + display vs. 3.6× in upscale stores.

**Figure 9 — Price sensitivity by region and store type**

![Figure 9](charts/09_region_and_tier.png)

## Run it yourself

```bash
pip install -r requirements.txt
# 1. download the dataset into data/raw/ (see data/README.md)
python src/prepare_data.py data/raw/dunnhumby_-_Breakfast_at_the_Frat.xlsx
# 2. run the analysis: writes every chart to charts/ and every table to outputs/
python src/analysis.py
```

```
├── README.md              ← the write-up
├── src/
│   ├── prepare_data.py    ← Excel → 3 clean CSVs
│   └── analysis.py        ← all the analysis code, in question order
├── charts/                ← Figures 1–9
├── outputs/               ← result tables (CSV) for every question
└── data/README.md         ← how to get the data (raw data is not included)
```

<sub>Data: dunnhumby "Breakfast at the Frat" Source File, used for educational purposes. Raw data is not redistributed here.</sub>
