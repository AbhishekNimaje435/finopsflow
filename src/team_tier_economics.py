"""
Team x plan tier cost matrix banata hai.
Row sums = har team ka total cost (focus_billing, Tags se).
Column sums = har tier ka total allocated cost (unit_economics_daily).
IPF se dono totals match hote hain, shuru mein assumed team mix se.
Output: main.team_tier_cost table
"""
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "finops.duckdb"

TIERS = ["Free", "Premium", "Enterprise"]

# Assumption: har team ka starting tier mix. IPF ise dono totals se match karta hai.
TEAM_MIX = {
    "checkout":  {"Free": 0.1, "Premium": 0.3, "Enterprise": 0.6},
    "search":    {"Free": 0.6, "Premium": 0.3, "Enterprise": 0.1},
    "analytics": {"Free": 0.2, "Premium": 0.4, "Enterprise": 0.4},
    "platform":  {"Free": 0.4, "Premium": 0.3, "Enterprise": 0.3},
}


def ipf(seed, row_totals, col_totals, iterations=500):
    m = seed.copy()
    for _ in range(iterations):
        m *= (row_totals / m.sum(axis=1))[:, None]
        m *= (col_totals / m.sum(axis=0))[None, :]
    return m


def main():
    con = duckdb.connect(str(DB_PATH))

    team_totals = dict(con.execute(
        "SELECT Tags, SUM(EffectiveCost) FROM main.focus_billing GROUP BY Tags"
    ).fetchall())
    tier_totals = dict(con.execute(
        "SELECT plan_tier, SUM(allocated_cost) FROM main.unit_economics_daily GROUP BY plan_tier"
    ).fetchall())
    user_days = dict(con.execute(
        "SELECT plan_tier, SUM(active_users) FROM main.daily_active_users GROUP BY plan_tier"
    ).fetchall())

    teams = list(TEAM_MIX)
    row_t = np.array([team_totals[t] for t in teams], dtype=float)
    col_t = np.array([tier_totals[k] for k in TIERS], dtype=float)
    seed = np.array([[TEAM_MIX[t][k] * row_t[i] for k in TIERS]
                     for i, t in enumerate(teams)])

    matrix = ipf(seed, row_t, col_t)

    con.execute("""
        CREATE OR REPLACE TABLE team_tier_cost (
            team VARCHAR, plan_tier VARCHAR,
            allocated_cost DOUBLE, user_days BIGINT, cost_per_user DOUBLE
        )
    """)
    rows = []
    for i, team in enumerate(teams):
        for j, tier in enumerate(TIERS):
            ud = int(user_days[tier])
            cpu = col_t[j] / ud  # cost per user tier ki property hai
            rows.append((team, tier, float(matrix[i, j]), ud, float(cpu)))
    con.executemany("INSERT INTO team_tier_cost VALUES (?, ?, ?, ?, ?)", rows)
    con.close()

    print("Team x tier allocated cost (USD, millions):")
    print(f"{'team':<11}" + "".join(f"{t:>12}" for t in TIERS) + f"{'row total':>12}")
    for i, team in enumerate(teams):
        cells = "".join(f"{matrix[i, j] / 1e6:>12.3f}" for j in range(len(TIERS)))
        print(f"{team:<11}{cells}{matrix[i].sum() / 1e6:>12.3f}")

    print("\nCheck (difference should be ~0):")
    print(f"  max row diff: {np.abs(matrix.sum(axis=1) - row_t).max():.6f}")
    print(f"  max col diff: {np.abs(matrix.sum(axis=0) - col_t).max():.6f}")

    print("\nCost per user by tier:")
    for j, tier in enumerate(TIERS):
        print(f"  {tier:<11} {col_t[j] / int(user_days[tier]):.2f}")


if __name__ == "__main__":
    main()