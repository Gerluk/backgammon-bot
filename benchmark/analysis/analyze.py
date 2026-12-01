import re
import sys
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Przy tworzeniu kodu w tym pliku korzystano z pomocy AI.

DPI = 200

def build_summary(df):
    rows = []
    for matchup_id, group in df.groupby("matchupId", sort=False):
        games = len(group)
        side_a_wins = (group["winnerSide"] == "A").sum()
        rows.append({
            "matchup": matchup_id,
            "games": games,
            "sideALabel": group["sideALabel"].iloc[0],
            "sideBLabel": group["sideBLabel"].iloc[0],
            "winRateA_%": round(side_a_wins / games * 100, 2),
            "gammonRate_%": round(group["gammon"].mean() * 100, 2),
            "backgammonRate_%": round(group["backgammon"].mean() * 100, 2),
            "avgTurns": round(group["turnCount"].mean(), 2),
            "avgDecisionMs_A": round(group["sideAAvgDecisionMillis"].mean(), 3),
            "avgDecisionMs_B": round(group["sideBAvgDecisionMillis"].mean(), 3),
        })
    return pd.DataFrame(rows)

def add_white_win(df):
    df = df.copy()
    df["aWon"] = df["winnerSide"] == "A"
    df["whiteWon"] = ((df["sideAColor"] == "WHITE") & (df["winnerSide"] == "A")) | \
                     ((df["sideAColor"] == "BLACK") & (df["winnerSide"] == "B"))
    return df

def build_color_summary(df):
    rows = []
    for matchup_id, group in df.groupby("matchupId", sort=False):
        as_white = group[group["sideAColor"] == "WHITE"]
        as_black = group[group["sideAColor"] == "BLACK"]
        rows.append({
            "matchup": matchup_id,
            "gamesAsWhite": len(as_white),
            "gamesAsBlack": len(as_black),
            "winRateA_asWhite_%": round(as_white["aWon"].mean() * 100, 2),
            "winRateA_asBlack_%": round(as_black["aWon"].mean() * 100, 2),
            "whiteWinRate_%": round(group["whiteWon"].mean() * 100, 2),
        })
    return pd.DataFrame(rows)

def build_win_type_summary(df):
    rows = []
    for matchup_id, group in df.groupby("matchupId", sort=False):
        games = len(group)
        row = {"matchup": matchup_id, "games": games}
        for side in ("A", "B"):
            won = group[group["winnerSide"] == side]
            wins = len(won)
            plain_gammon = int((won["gammon"] & ~won["backgammon"]).sum())
            backgammon = int(won["backgammon"].sum())
            row[f"wins{side}"] = wins
            row[f"gammonWins{side}_%games"] = round(plain_gammon / games * 100, 2)
            row[f"backgammonWins{side}_%games"] = round(backgammon / games * 100, 2)
            row[f"gammonShare{side}_%wins"] = round(plain_gammon / wins * 100, 2) if wins else None
            row[f"backgammonShare{side}_%wins"] = round(backgammon / wins * 100, 2) if wins else None
        rows.append(row)
    return pd.DataFrame(rows)

def print_overall_white(df, mask, name):
    sub = df[mask]
    n = len(sub)
    k = int(sub["whiteWon"].sum())
    print(f"{name}: biały wygrał {k}/{n} ({k / n * 100:.1f}%)")

def short_label(label):
    m = re.search(r"depth=(\d+)", label)
    if m:
        return f"Expectiminimax d={m.group(1)}"
    m = re.search(r"sims=(\d+)", label)
    if m:
        return f"Monte Carlo N={m.group(1)}"
    return "Bot losowy" if label == "Random" else label

def save(fig, out_dir, name):
    fig.tight_layout()
    fig.savefig(out_dir / f"{name}.pdf")
    fig.savefig(out_dir / f"{name}.png", dpi=DPI)
    plt.close(fig)

def plot_vs_random(summary, out_dir):
    data = summary[summary["sideBLabel"] == "Random"]
    labels = [short_label(l) for l in data["sideALabel"]]
    metrics = [("winRateA_%", "Wygrane"), ("gammonRate_%", "Gammony"),
               ("backgammonRate_%", "Backgammony")]
    width = 0.25
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for i, (col, name) in enumerate(metrics):
        xs = [x + (i - 1) * width for x in range(len(labels))]
        bars = ax.bar(xs, data[col], width, label=name)

        for j, bar in enumerate(bars):
            padding = 4 if name == "Wygrane" and labels[j] == "Monte Carlo N=100" else 1
            ax.annotate(
                f"{bar.get_height():.1f}",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center", va="bottom",
                fontsize=10,
                xytext=(0, padding),
                textcoords="offset points"
            )
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=30, fontsize=10)
    ax.tick_params(axis="y", labelsize=10)
    ax.set_ylabel("Odsetek partii [%]", fontsize=11)
    ax.set_ylim(0, 112)
    ax.legend(loc="lower right", fontsize=10)
    save(fig, out_dir, "vs_random_rates")

    fig, ax = plt.subplots(figsize=(5, 4))
    bars = ax.bar(labels, data["avgTurns"], color="tab:red", width=0.5)
    ax.bar_label(bars, fmt="%.1f", fontsize=10, padding=2)
    ax.tick_params(axis="x", labelrotation=30, labelsize=10)
    ax.tick_params(axis="y", labelsize=10)
    ax.set_ylabel("Średnia liczba tur", fontsize=11)
    ax.set_ylim(0, data["avgTurns"].max() * 1.15)
    save(fig, out_dir, "vs_random_turns")

def lines_by_depth(duel, column, ylabel, out_dir, name, ylim=None, baseline=None):
    fig, ax = plt.subplots(figsize=(7, 4.5))

    for d, sub in duel.groupby("d"):
        sub = sub.sort_values("n")
        ax.plot(sub["n"], sub[column], marker="o",
                label=f"Expectiminimax d={d}")

    if baseline is not None:
        ax.axhline(baseline, color="gray", linestyle="--", linewidth=1)

    ax.set_xticks(sorted(duel["n"].unique()))
    ax.set_xlabel("Liczba symulacji Monte Carlo $N$", fontsize=13)
    ax.set_ylabel(ylabel, fontsize=14)

    ax.tick_params(axis="both", labelsize=13)

    if ylim:
        ax.set_ylim(*ylim)

    ax.grid(alpha=0.3)
    ax.legend(fontsize=13)

    fig.tight_layout()
    save(fig, out_dir, name)

def plot_win_types(win_types, out_dir):
    duel = win_types[win_types["matchup"].str.contains("MonteCarlo")
                     & ~win_types["matchup"].str.contains("Random")].copy()
    duel["d"] = duel["matchup"].str.extract(r"depth=(\d+)")[0].astype(int)
    duel["n"] = duel["matchup"].str.extract(r"sims=(\d+)")[0].astype(int)

    panels = [
        ("gammonWinsA_%games", "Gammony wygrane przez Expectiminimax [%]", "duel_gammon_wins_em", "em"),
        ("backgammonWinsA_%games", "Backgammony wygrane przez Expectiminimax [%]", "duel_backgammon_wins_em", "em"),
        ("gammonWinsB_%games", "Gammony wygrane przez Monte Carlo [%]", "duel_gammon_wins_mc", "mc"),
        ("backgammonWinsB_%games", "Backgammony wygrane przez Monte Carlo [%]", "duel_backgammon_wins_mc", "mc"),
    ]

    for column, ylabel, name, _ in panels:
        fig, ax = plt.subplots(figsize=(7, 5.5))

        for d, sub in duel.groupby("d"):
            sub = sub.sort_values("n")
            ax.plot(sub["n"], sub[column], marker="o",
                    label=f"Expectiminimax d={d}")

        ax.set_xticks(sorted(duel["n"].unique()))
        ax.set_xlabel("Liczba symulacji Monte Carlo $N$", fontsize=13)
        ax.set_ylabel(ylabel, fontsize=14)

        ax.tick_params(axis="both", labelsize=13)

        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=13)

        fig.tight_layout()
        save(fig, out_dir, name)

def plot_heatmap(duel, out_dir):
    pivot = duel.pivot(index="d", columns="n", values="winRateA_%").sort_index()
    fig, ax = plt.subplots(figsize=(6, 4))
    im = ax.imshow(pivot.values, cmap="RdYlGn", vmin=50, vmax=100, aspect="auto")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    ax.set_xlabel("Liczba symulacji Monte Carlo $N$")
    ax.set_ylabel("Głębokość Expectiminimax $d$")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", color="black")
    fig.colorbar(im, ax=ax, label="Odsetek wygranych Expectiminimax [%]")
    save(fig, out_dir, "duel_heatmap")

def plot_decision_time(duel, out_dir):
    em = duel.groupby("d")["avgDecisionMs_A"].mean()
    mc = duel.groupby("n")["avgDecisionMs_B"].mean()
    labels = [f"d={d}" for d in em.index] + [f"N={n}" for n in mc.index]
    values = list(em.values) + list(mc.values)
    colors = ["tab:blue"] * len(em) + ["tab:orange"] * len(mc)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(labels, values, color=colors)
    ax.set_yscale("log")
    ax.bar_label(bars, labels=[f"{v:.3f}" for v in values], fontsize=8, padding=2)
    ax.set_ylabel("Średni czas decyzji [ms] (skala logarytmiczna)")
    ax.set_ylim(min(values) / 2, max(values) * 5)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="tab:blue"),
                       plt.Rectangle((0, 0), 1, 1, color="tab:orange")],
              labels=["Expectiminimax", "Monte Carlo"], loc="upper left")
    save(fig, out_dir, "decision_time_log")

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(mc.index, mc.values, marker="o", color="tab:orange")
    ax.set_xticks(list(mc.index))
    ax.set_xlabel("Liczba symulacji Monte Carlo $N$")
    ax.set_ylabel("Średni czas decyzji [ms]")
    ax.set_ylim(0, mc.values.max() * 1.15)
    ax.grid(alpha=0.3)
    save(fig, out_dir, "decision_time_mc_linear")

def plot_quality_vs_cost(duel, out_dir):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(duel["avgDecisionMs_A"], duel["winRateA_%"], color="tab:blue",
               label="Expectiminimax")
    ax.scatter(duel["avgDecisionMs_B"], 100 - duel["winRateA_%"], color="tab:orange",
               label="Monte Carlo")
    for _, r in duel.iterrows():
        ax.annotate(f"d={r['d']}", (r["avgDecisionMs_A"], r["winRateA_%"]),
                    fontsize=6, xytext=(3, 3), textcoords="offset points")
        ax.annotate(f"N={r['n']}", (r["avgDecisionMs_B"], 100 - r["winRateA_%"]),
                    fontsize=6, xytext=(3, 3), textcoords="offset points")
    ax.set_xscale("log")
    ax.set_xlabel("Średni czas decyzji bota [ms] (skala logarytmiczna)")
    ax.set_ylabel("Odsetek wygranych bota w pojedynkach [%]")
    ax.axhline(50, color="gray", linestyle="--", linewidth=1)
    ax.grid(alpha=0.3)
    ax.legend()
    save(fig, out_dir, "quality_vs_cost")

def plot_color_split(color_summary, out_dir):
    data = color_summary.reset_index(drop=True)
    labels = [m.replace("Expectiminimax", "EM").replace("MonteCarlo", "MC")
              .replace("(depth=", " d=").replace("(sims=", " N=").replace(")", "")
              for m in data["matchup"]]
    xs = range(len(data))
    width = 0.4
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar([x - width / 2 for x in xs], data["winRateA_asWhite_%"], width,
           label="Strona A białymi")
    ax.bar([x + width / 2 for x in xs], data["winRateA_asBlack_%"], width,
           label="Strona A czarnymi")
    ax.set_xticks(list(xs))
    ax.set_xticklabels(labels, rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("Odsetek wygranych strony A [%]")
    ax.set_ylim(0, 105)
    ax.legend(loc="lower left")
    ax.grid(axis="y", alpha=0.3)
    save(fig, out_dir, "color_split")

def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "benchmark-results.csv")
    df = pd.read_csv(path)
    df["gammon"] = df["gammon"].astype(str).str.lower() == "true"
    df["backgammon"] = df["backgammon"].astype(str).str.lower() == "true"

    summary = build_summary(df)

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", None)
    print(summary.to_string(index=False))

    out_path = path.with_name(path.stem + "-summary.csv")
    summary.to_csv(out_path, index=False)
    print(f"\nZapisano podsumowanie do {out_path}")

    df = add_white_win(df)
    color_summary = build_color_summary(df)
    print("\nWyniki wg koloru:")
    print(color_summary.to_string(index=False))
    colors_path = path.with_name(path.stem + "-colors.csv")
    color_summary.to_csv(colors_path, index=False)
    print(f"\nZapisano wyniki wg koloru do {colors_path}\n")

    is_random = df["matchupId"].str.contains("Random")
    print_overall_white(df, is_random, "Serie z botem losowym")
    print_overall_white(df, ~is_random, "Pojedynki EM vs MC")
    print_overall_white(df, df["matchupId"].str.len() > 0, "Wszystkie partie")

    out_dir = path.parent / "plots"
    out_dir.mkdir(exist_ok=True)

    duel = summary[summary["sideALabel"].str.startswith("Expectiminimax")
                   & summary["sideBLabel"].str.startswith("MonteCarlo")].copy()
    duel["d"] = duel["sideALabel"].str.extract(r"depth=(\d+)")[0].astype(int)
    duel["n"] = duel["sideBLabel"].str.extract(r"sims=(\d+)")[0].astype(int)

    plot_vs_random(summary, out_dir)
    lines_by_depth(duel, "winRateA_%", "Odsetek wygranych Expectiminimax [%]",
                   out_dir, "duel_winrate_vs_n", ylim=(50, 100), baseline=50)
    lines_by_depth(duel, "avgTurns", "Średnia liczba tur",
                   out_dir, "duel_turns_vs_n")
    plot_heatmap(duel, out_dir)
    plot_decision_time(duel, out_dir)
    plot_quality_vs_cost(duel, out_dir)
    plot_color_split(color_summary, out_dir)
    print(f"Zapisano wykresy do {out_dir}")

    win_types = build_win_type_summary(df)
    print("\nTypy wygranych wg strony:")
    print(win_types.to_string(index=False))
    win_types_path = path.with_name(path.stem + "-wintypes.csv")
    win_types.to_csv(win_types_path, index=False)
    print(f"\nZapisano typy wygranych do {win_types_path}\n")
    plot_win_types(win_types, out_dir)

if __name__ == "__main__":
    main()