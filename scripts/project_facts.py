"""Compute every headline number used across documents; saves data/project_facts.json."""
from __future__ import annotations

import json
import math
import statistics as st

from common import DELIVERABLES, load_clean

rows, stats = load_clean()


def corr(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def q(vals, p):
    s = sorted(vals)
    i = (len(s) - 1) * p
    lo = int(i)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)


facts = {}
facts["counts"] = {
    "raw_rows": stats["raw_rows"], "clean_rows": stats["clean_rows"], "removed_rows": len(stats["removed_rows"]),
    "trimmed_cells": stats["trimmed_cells"], "trimmed_rows": stats["trimmed_rows"],
    "exact_duplicates": 0, "potential_dupe_groups": 1, "potential_dupe_rows": len(stats["potential_dupes"]),
    "platforms": len({r["Platform"] for r in rows}),
    "platform_families": len({r["Platform_Family"] for r in rows}),
    "genres": len({r["Genre"] for r in rows}),
    "publishers_named": len({r["Publisher"] for r in rows if r["Publisher"] != "Unknown Publisher"}),
    "publishers_total": len({r["Publisher"] for r in rows}),
    "developers_named": len({r["Developer"] for r in rows if r["Developer"] != "Unknown Developer"}),
}
n = len(rows)

def missing_count(key):
    return sum(1 for r in rows if r[key] is None)

facts["missing"] = {
    "critic_score": {"n": missing_count("Critic_Score"), "pct": round(missing_count("Critic_Score") / n * 100, 1)},
    "critic_count": {"n": missing_count("Critic_Count"), "pct": round(missing_count("Critic_Count") / n * 100, 1)},
    "user_score": {"n": missing_count("User_Score"), "pct": round(missing_count("User_Score") / n * 100, 1)},
    "user_count": {"n": missing_count("User_Count"), "pct": round(missing_count("User_Count") / n * 100, 1)},
    "developer": {"n": sum(1 for r in rows if r["Developer"] == "Unknown Developer"), "pct": round(sum(1 for r in rows if r["Developer"] == "Unknown Developer") / n * 100, 1)},
    "publisher": {"n": sum(1 for r in rows if r["Publisher"] == "Unknown Publisher"), "pct": round(sum(1 for r in rows if r["Publisher"] == "Unknown Publisher") / n * 100, 1)},
    "rating": {"n": sum(1 for r in rows if r["Rating"] == "Unrated"), "pct": round(sum(1 for r in rows if r["Rating"] == "Unrated") / n * 100, 1)},
    "year": {"n": sum(1 for r in rows if r["Year_of_Release"] is None), "pct": round(sum(1 for r in rows if r["Year_of_Release"] is None) / n * 100, 1)},
    "post_cutoff": len(stats["year_anomaly"]),
}
facts["sentinels"] = {"year_na": stats["sentinel_year"], "user_tbd": stats["sentinel_user_tbd"]}
facts["scored"] = {
    "critic_scored": sum(1 for r in rows if r["Critic_Score"] is not None),
    "user_scored": sum(1 for r in rows if r["User_Score"] is not None),
    "both_scored": sum(1 for r in rows if r["Critic_Score"] is not None and r["User_Score"] is not None),
}

sales_keys = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]
totals = {k: round(sum(r[k] for r in rows), 2) for k in sales_keys}
facts["sales_totals"] = totals
facts["regional_share_pct"] = {k.replace("_Sales", ""): round(totals[k] / totals["Global_Sales"] * 100, 1) for k in sales_keys[:-1]}

num_stats = {}
for key in ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales", "Critic_Score", "Critic_Count", "User_Score", "User_Count", "Years_Since_Release"]:
    vals = [r[key] for r in rows if r[key] is not None]
    mean = sum(vals) / len(vals)
    sd = st.stdev(vals)
    skew = len(vals) / ((len(vals) - 1) * (len(vals) - 2)) * sum(((x - mean) / sd) ** 3 for x in vals)
    num_stats[key] = {
        "n": len(vals), "missing": n - len(vals), "mean": round(mean, 3), "median": round(q(vals, 0.5), 3),
        "sd": round(sd, 3), "min": round(min(vals), 3), "q1": round(q(vals, 0.25), 3), "q3": round(q(vals, 0.75), 3),
        "max": round(max(vals), 3), "iqr": round(q(vals, 0.75) - q(vals, 0.25), 3), "skew": round(skew, 3),
    }
facts["numeric"] = num_stats

gs = [r["Global_Sales"] for r in rows]
q1, q3 = q(gs, 0.25), q(gs, 0.75)
iqr = q3 - q1
ub = q3 + 1.5 * iqr
outliers = [r for r in rows if r["Global_Sales"] > ub]
facts["outliers"] = {
    "q1": round(q1, 3), "q3": round(q3, 3), "iqr": round(iqr, 3), "lower_fence": round(q1 - 1.5 * iqr, 3), "upper_fence": round(ub, 3),
    "count": len(outliers), "pct_games": round(len(outliers) / n * 100, 1),
    "sales_share_pct": round(sum(r["Global_Sales"] for r in outliers) / sum(gs) * 100, 1),
    "max_non_outlier": round(max(g for g in gs if g <= ub), 2),
}

# genres
genre = {}
for r in rows:
    g = genre.setdefault(r["Genre"], {"games": 0, "sales": 0.0, "critic": []})
    g["games"] += 1
    g["sales"] += r["Global_Sales"]
    if r["Critic_Score"] is not None:
        g["critic"].append(r["Critic_Score"])
facts["genres"] = {k: {"games": v["games"], "sales": round(v["sales"], 2), "share_pct": round(v["sales"] / totals["Global_Sales"] * 100, 1),
                       "avg_sales": round(v["sales"] / v["games"], 2), "avg_critic": round(sum(v["critic"]) / len(v["critic"]), 1)}
                   for k, v in sorted(genre.items(), key=lambda kv: -kv[1]["sales"])}

# families
fam = {}
for r in rows:
    f = fam.setdefault(r["Platform_Family"], {"games": 0, "sales": 0.0, "na": 0.0, "eu": 0.0, "jp": 0.0, "other": 0.0, "critic": []})
    f["games"] += 1
    f["sales"] += r["Global_Sales"]
    for k, src in [("na", "NA_Sales"), ("eu", "EU_Sales"), ("jp", "JP_Sales"), ("other", "Other_Sales")]:
        f[k] += r[src]
    if r["Critic_Score"] is not None:
        f["critic"].append(r["Critic_Score"])
facts["families"] = {k: {"games": v["games"], "sales": round(v["sales"], 1), "share_pct": round(v["sales"] / totals["Global_Sales"] * 100, 1),
                         "na": round(v["na"], 1), "eu": round(v["eu"], 1), "jp": round(v["jp"], 1), "other": round(v["other"], 1),
                         "jp_share_pct": round(v["jp"] / v["sales"] * 100, 1) if v["sales"] else 0,
                         "avg_critic": round(sum(v["critic"]) / len(v["critic"]), 1) if v["critic"] else None}
                     for k, v in sorted(fam.items(), key=lambda kv: -kv[1]["sales"])}

# publishers
pub = {}
for r in rows:
    p = pub.setdefault(r["Publisher"], {"games": 0, "sales": 0.0, "critic": []})
    p["games"] += 1
    p["sales"] += r["Global_Sales"]
    if r["Critic_Score"] is not None:
        p["critic"].append(r["Critic_Score"])
facts["top_publishers"] = [{"name": k, "games": v["games"], "sales": round(v["sales"], 1),
                            "share_pct": round(v["sales"] / totals["Global_Sales"] * 100, 1),
                            "avg_critic": round(sum(v["critic"]) / len(v["critic"]), 1) if v["critic"] else None}
                           for k, v in sorted(pub.items(), key=lambda kv: -kv[1]["sales"])[:10]]

# yearly
yearly = {}
for r in rows:
    y = r["Year_of_Release"]
    if y is None or r["Year_Flag"] == "After 2016 cutoff":
        continue
    e = yearly.setdefault(y, {"games": 0, "sales": 0.0})
    e["games"] += 1
    e["sales"] += r["Global_Sales"]
facts["yearly"] = {str(k): {"games": v["games"], "sales": round(v["sales"], 1)} for k, v in sorted(yearly.items())}
facts["peak_year"] = max(yearly.items(), key=lambda kv: kv[1]["sales"])[0]
facts["peak_year_sales"] = round(yearly[facts["peak_year"]]["sales"], 1)
facts["min_trend_year_sales_2016"] = round(yearly[2016]["sales"], 1)

facts["top_games"] = [{"name": r["Name"], "platform": r["Platform"], "year": r["Year_of_Release"], "genre": r["Genre"],
                       "sales": r["Global_Sales"], "critic": r["Critic_Score"], "user": r["User_Score"]}
                      for r in sorted(rows, key=lambda r: -r["Global_Sales"])[:10]]

# sales tier
tier = {}
for r in rows:
    t = tier.setdefault(r["Sales_Tier"], {"games": 0, "sales": 0.0, "critic": [], "user": [], "gap": []})
    t["games"] += 1
    t["sales"] += r["Global_Sales"]
    if r["Critic_Score"] is not None:
        t["critic"].append(r["Critic_Score"])
    if r["User_Score"] is not None:
        t["user"].append(r["User_Score"])
    if r["Critic_User_Gap"] is not None:
        t["gap"].append(r["Critic_User_Gap"])
facts["tiers"] = {k: {"games": v["games"], "sales": round(v["sales"], 1), "avg_sales": round(v["sales"] / v["games"], 2),
                      "avg_critic": round(sum(v["critic"]) / len(v["critic"]), 1) if v["critic"] else None,
                      "avg_user": round(sum(v["user"]) / len(v["user"]), 2) if v["user"] else None,
                      "avg_gap": round(sum(v["gap"]) / len(v["gap"]), 2) if v["gap"] else None}
                  for k, v in sorted(tier.items(), key=lambda kv: -kv[1]["sales"] / kv[1]["games"])}

# score coverage bias
scored_rows = [r for r in rows if r["Critic_Score"] is not None]
unscored_rows = [r for r in rows if r["Critic_Score"] is None]
facts["coverage_bias"] = {
    "scored_mean_sales": round(sum(r["Global_Sales"] for r in scored_rows) / len(scored_rows), 3),
    "unscored_mean_sales": round(sum(r["Global_Sales"] for r in unscored_rows) / len(unscored_rows), 3),
    "scored_median_sales": round(st.median([r["Global_Sales"] for r in scored_rows]), 2),
    "unscored_median_sales": round(st.median([r["Global_Sales"] for r in unscored_rows]), 2),
    "scored_sales_share_pct": round(sum(r["Global_Sales"] for r in scored_rows) / totals["Global_Sales"] * 100, 1),
    "scored_games_share_pct": round(len(scored_rows) / n * 100, 1),
    "unscored_games_share_pct": round(len(unscored_rows) / n * 100, 1),
}
eras = [(1980, 1999), (2000, 2005), (2006, 2010), (2011, 2016)]
facts["era_coverage"] = []
for a, b in eras:
    sub = [r for r in rows if r["Year_of_Release"] is not None and a <= r["Year_of_Release"] <= b]
    mc = sum(1 for r in sub if r["Critic_Score"] is None)
    mu = sum(1 for r in sub if r["User_Score"] is None)
    facts["era_coverage"].append({"era": f"{a}-{b}", "games": len(sub),
                                   "missing_critic": mc, "missing_critic_pct": round(mc / len(sub) * 100, 1),
                                   "missing_user": mu, "missing_user_pct": round(mu / len(sub) * 100, 1)})

# missingness by family
fam_cov = []
for k, v in facts["families"].items():
    sub = [r for r in rows if r["Platform_Family"] == k]
    mc = sum(1 for r in sub if r["Critic_Score"] is None)
    mu = sum(1 for r in sub if r["User_Score"] is None)
    my = sum(1 for r in sub if r["Year_of_Release"] is None)
    fam_cov.append({"family": k, "games": len(sub), "missing_year": my, "missing_critic": mc,
                    "missing_critic_pct": round(mc / len(sub) * 100, 1), "missing_user": mu,
                    "missing_user_pct": round(mu / len(sub) * 100, 1)})
facts["family_coverage"] = fam_cov

# missing critic by genre
genre_cov = []
for g, v in facts["genres"].items():
    sub = [r for r in rows if r["Genre"] == g]
    mc = sum(1 for r in sub if r["Critic_Score"] is None)
    genre_cov.append({"genre": g, "games": len(sub), "missing_critic": mc, "missing_critic_pct": round(mc / len(sub) * 100, 1)})
facts["genre_coverage"] = sorted(genre_cov, key=lambda x: -x["missing_critic_pct"])

# correlations
sc = [(r["Critic_Score"], r["Global_Sales"], r["User_Score"]) for r in scored_rows]
facts["correlations"] = {
    "critic_vs_global_pearson": round(corr([a for a, b, c in sc], [b for a, b, c in sc]), 3),
    "critic_vs_log_global": round(corr([a for a, b, c in sc], [math.log(1 + b) for a, b, c in sc]), 3),
    "user_vs_global_pearson": round(corr([c for r in rows if r["User_Score"] is not None for c in [r["User_Score"]]],
                                         [r["Global_Sales"] for r in rows if r["User_Score"] is not None]), 3),
    "critic_vs_user": round(corr([a for a, b, c in sc if c is not None], [c for a, b, c in sc if c is not None]), 3),
    "n_both_scores": sum(1 for a, b, c in sc if c is not None),
    "mean_critic_minus_user_10": round(sum(a / 10 - c for a, b, c in sc if c is not None) / sum(1 for a, b, c in sc if c is not None), 2),
    "pct_user_higher": round(sum(1 for a, b, c in sc if c is not None and a / 10 - c < 0) / sum(1 for a, b, c in sc if c is not None) * 100, 1),
}

# developer concentration
top10_pub_share = round(sum(p["sales"] for p in facts["top_publishers"]) / totals["Global_Sales"] * 100, 1)
facts["concentration"] = {
    "top10_publishers_share_pct": top10_pub_share,
    "nintendo_share_pct": facts["top_publishers"][0]["share_pct"],
    "top10_games_sales": round(sum(g["sales"] for g in facts["top_games"]), 2),
    "top10_games_share_pct": round(sum(g["sales"] for g in facts["top_games"]) / totals["Global_Sales"] * 100, 2),
    "top10_games_platforms_counts": {p: sum(1 for g in facts["top_games"] if g["platform"] == p) for p in sorted({g["platform"] for g in facts["top_games"]})},
}
facts["sales_check_rows"] = stats["sales_mismatch"]
facts["year_anomaly_rows"] = stats["year_anomaly"]
facts["potential_dupes"] = stats["potential_dupes"]
facts["removed_rows"] = stats["removed_rows"]
facts["lowercase_names"] = stats["lowercase_names"]

out_path = DELIVERABLES / ".." / "data" / "project_facts.json"
out_path.write_text(json.dumps(facts, indent=1), encoding="utf-8")
print(json.dumps({k: facts[k] for k in ["counts", "missing", "sales_totals", "regional_share_pct", "outliers", "coverage_bias", "correlations", "concentration", "peak_year", "peak_year_sales"]}, indent=1))
print("era coverage:", facts["era_coverage"])
print("tiers:", facts["tiers"])
print("families:", facts["families"])
print("numeric Global/Critic/User:", {k: facts["numeric"][k] for k in ["Global_Sales", "Critic_Score", "User_Score"]})
