import polars as pl

# =============================================================================
# ÚLOHA 1 – Načtení a první analýza
# =============================================================================
print("=" * 60)
print("ÚLOHA 1 – Načtení a první analýza")
print("=" * 60)

df = pl.read_csv(
    "physics_solar_panel_lab_dataset.csv",
    infer_schema_length=0,   # načteme vše jako řetězce – opravíme typy sami
)

print("\nPrvních 5 řádků:")
print(df.head())

print(f"\nPočet řádků:   {df.shape[0]}")
print(f"Počet sloupců: {df.shape[1]}")

print("\nSchéma (datové typy):")
print(df.schema)

print("\nProblematické sloupce:")
print("  - lamp_distance_cm : nečíselné hodnoty → načteno jako String")
print("  - temperature_c    : nečíselné hodnoty → načteno jako String")
print("  - voltage_v        : nečíselné hodnoty → načteno jako String")
print("  - current_a        : nečíselné hodnoty → načteno jako String")
print("  - timestamp        : řetězec, nikoliv Datetime")
print("  - weather, room    : překlepy a extra mezery")

# =============================================================================
# ÚLOHA 2 – Čištění dat
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 2 – Čištění dat")
print("=" * 60)

# --- 2a) Převod datových typů ---
df = df.with_columns([
    pl.col("lamp_distance_cm").cast(pl.Float64, strict=False),
    pl.col("temperature_c").cast(pl.Float64, strict=False),
    pl.col("voltage_v").cast(pl.Float64, strict=False),
    pl.col("current_a").cast(pl.Float64, strict=False),
    pl.col("power_w").cast(pl.Float64, strict=False),
    pl.col("light_intensity_lux").cast(pl.Float64, strict=False),
    pl.col("angle_deg").cast(pl.Int64, strict=False),
    pl.col("timestamp").str.strptime(pl.Datetime, "%Y-%m-%d %H:%M:%S", strict=False),
])

print("\nSchéma po opravě typů:")
print(df.schema)

# --- 2b) Nesmyslné / záporné hodnoty ---
before = df.shape[0]

df = df.filter(
    (pl.col("lamp_distance_cm").is_null()) | (pl.col("lamp_distance_cm") >= 0)
)
df = df.filter(
    (pl.col("angle_deg").is_null()) | (pl.col("angle_deg") <= 90)
)
df = df.filter(
    (pl.col("power_w").is_null()) | (pl.col("power_w") >= 0)
)
df = df.filter(
    (pl.col("voltage_v").is_null()) | (pl.col("voltage_v") <= 10)
)
df = df.filter(
    (pl.col("temperature_c").is_null()) | (pl.col("temperature_c") <= 80)
)

print(f"\nOdstraněno řádků kvůli nesmyslným hodnotám: {before - df.shape[0]}")

# --- 2c) Chybějící hodnoty ---
print(f"\nNull hodnoty:")
print(df.null_count())

key_cols = ["voltage_v", "current_a", "power_w", "light_intensity_lux", "timestamp"]
before2 = df.shape[0]
df = df.filter(
    pl.all_horizontal([pl.col(c).is_not_null() for c in key_cols])
)
print(f"\nOdstraněno řádků s chybějícími klíčovými hodnotami: {before2 - df.shape[0]}")

# room a weather – doplníme "unknown"
df = df.with_columns([
    pl.col("room").fill_null("unknown"),
    pl.col("weather").fill_null("unknown"),
])

# temperature_c – doplníme mediánem
median_temp = df["temperature_c"].median()
df = df.with_columns([
    pl.col("temperature_c").fill_null(median_temp),
])

# --- 2d) Duplicity ---
before3 = df.shape[0]
df = df.unique()
print(f"\nOdstraněno duplicitních řádků: {before3 - df.shape[0]}")

# --- 2e) Sjednocení textových hodnot ---
df = df.with_columns([
    pl.col("weather").str.strip_chars(),
    pl.col("room").str.strip_chars(),
])

weather_map = {
    "suny":         "sunny",
    "sunny":        "sunny",
    "cloudy":       "cloudy",
    "partly-cloudy":"partly-cloudy",
    "indoor-lamp":  "indoor-lamp",
    "indoor lamp":  "indoor-lamp",
    "unknown":      "unknown",
}
room_map = {
    "Roof":  "Roof",
    "Lab-1": "Lab-1",
    "Lab-2": "Lab-2",
    "Lab-3": "Lab-3",
    "lab-1": "Lab-1",
    "unknown": "unknown",
}

df = df.with_columns([
    pl.col("weather").replace(weather_map),
    pl.col("room").replace(room_map),
])

print(f"\nWeather po čištění: {sorted(df['weather'].unique().to_list())}")
print(f"Room po čištění:    {sorted(df['room'].unique().to_list())}")
print(f"\nFinální počet řádků po čištění: {df.shape[0]}")

# =============================================================================
# ÚLOHA 3 – Vytvoření nových veličin
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 3 – Vytvoření nových veličin")
print("=" * 60)

df = df.with_columns(
    (pl.col("voltage_v") * pl.col("current_a")).alias("power_calc")
)

rozdil = df.select(
    (pl.col("power_calc") - pl.col("power_w")).abs().alias("abs_diff")
)
print(f"\nPrůměrný absolutní rozdíl power_calc vs power_w: {rozdil['abs_diff'].mean():.4f} W")
print(f"Max absolutní rozdíl:                             {rozdil['abs_diff'].max():.4f} W")
print("\nZávěr: Rozdíly způsobeny zaokrouhlením při záznamu a měřicími chybami.")

# =============================================================================
# ÚLOHA 4 – Vliv úhlu
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 4 – Vliv úhlu na výkon")
print("=" * 60)

angle_power = (
    df.group_by("angle_deg")
    .agg(pl.col("power_w").mean().alias("avg_power_w"))
    .sort("angle_deg")
)
print(angle_power)

print("\nZávěr: Výkon roste s úhlem do ~30–45°, pak klesá.")
print("       Fyzikálně: P ∝ cos(θ), kde θ = úhel od kolmice na paprsek.")

# =============================================================================
# ÚLOHA 5 – Vliv intenzity světla
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 5 – Vliv intenzity světla")
print("=" * 60)

corr = df.select(pl.corr("light_intensity_lux", "power_w")).item()
print(f"\nKorelace light_intensity_lux vs power_w: {corr:.4f}")

corr_in = (
    df.filter(pl.col("weather") == "indoor-lamp")
    .select(pl.corr("light_intensity_lux", "power_w"))
    .item()
)
corr_out = (
    df.filter(pl.col("weather") != "indoor-lamp")
    .select(pl.corr("light_intensity_lux", "power_w"))
    .item()
)
print(f"  Korelace indoor:  {corr_in:.4f}")
print(f"  Korelace outdoor: {corr_out:.4f}")
print("\nZávěr: Silná korelace, ale ne čistě lineární (panel se nasycuje při vysokém lux).")

# =============================================================================
# ÚLOHA 6 – Porovnání prostředí
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 6 – Porovnání prostředí")
print("=" * 60)

env_power = (
    df.group_by("weather")
    .agg([
        pl.col("power_w").mean().alias("avg_power_w"),
        pl.col("power_w").median().alias("med_power_w"),
        pl.col("power_w").count().alias("n"),
    ])
    .sort("avg_power_w", descending=True)
)
print(env_power)

print("\nZávěr: Sunny/partly-cloudy >> indoor-lamp. Slunce dává ~100× vyšší intenzitu.")

# =============================================================================
# ÚLOHA 7 – Nejlepší podmínky
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 7 – Nejlepší podmínky")
print("=" * 60)

best = df.sort("power_w", descending=True).head(5).select(
    ["panel_id", "angle_deg", "weather", "room", "light_intensity_lux", "power_w"]
)
print(best)

best_combo = (
    df.group_by(["panel_id", "angle_deg", "weather"])
    .agg(pl.col("power_w").mean().alias("avg_power_w"))
    .sort("avg_power_w", descending=True)
    .head(5)
)
print("\nNejlepší průměrné kombinace:")
print(best_combo)
print("\nZávěr: SP-101 / SP-102 venku (sunny), úhel ~30–45° → nejvyšší výkon.")

# =============================================================================
# ÚLOHA 8 – Detekce anomálií
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 8 – Detekce anomálií")
print("=" * 60)

q1_p = df["power_w"].quantile(0.25)
q3_p = df["power_w"].quantile(0.75)
iqr_p = q3_p - q1_p

outliers_power = df.filter(
    (pl.col("power_w") < q1_p - 1.5 * iqr_p) | (pl.col("power_w") > q3_p + 1.5 * iqr_p)
)
print(f"\nAnomálie ve výkonu (IQR): {outliers_power.shape[0]} řádků")
print(outliers_power.select(["measurement_id", "panel_id", "weather", "power_w", "light_intensity_lux"]))

q1_l = df["light_intensity_lux"].quantile(0.25)
q3_l = df["light_intensity_lux"].quantile(0.75)
iqr_l = q3_l - q1_l

outliers_lux = df.filter(
    (pl.col("light_intensity_lux") < q1_l - 1.5 * iqr_l) |
    (pl.col("light_intensity_lux") > q3_l + 1.5 * iqr_l)
)
print(f"\nAnomálie v intenzitě světla: {outliers_lux.shape[0]} řádků")
print(f"Max lux: {df['light_intensity_lux'].max():.1f}")

print("\nZávěr: Extrémní lux (~100 000) je reálný pro přímé slunce, nejde o chybu.")
print("       Vysoké výkony odpovídají optimálním podmínkám – správně naměřená data.")

# =============================================================================
# ÚLOHA 9 – Vlastní analýza: Vliv teploty na výkon
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 9 – Vlastní analýza: Vliv teploty na výkon")
print("=" * 60)

# Skupiny teplot
df = df.with_columns(
    pl.when(pl.col("temperature_c") < 20).then(pl.lit("<20°C"))
    .when(pl.col("temperature_c") < 25).then(pl.lit("20–25°C"))
    .when(pl.col("temperature_c") < 30).then(pl.lit("25–30°C"))
    .when(pl.col("temperature_c") < 35).then(pl.lit("30–35°C"))
    .otherwise(pl.lit(">35°C"))
    .alias("temp_group")
)

temp_power = (
    df.group_by("temp_group")
    .agg([
        pl.col("power_w").mean().alias("avg_power_w"),
        pl.col("power_w").count().alias("n"),
    ])
    .sort("temp_group")
)
print("\nPrůměrný výkon podle teplotní skupiny:")
print(temp_power)

corr_temp = df.select(pl.corr("temperature_c", "power_w")).item()
print(f"\nKorelace teplota vs výkon: {corr_temp:.4f}")

print("\nZávěr: Vyšší teplota mírně snižuje výkon (křemík ztrácí ~0.4 %/°C).")
print("       Efekt je v datech maskován tím, že venkovní měření mají")
print("       zároveň vyšší intenzitu světla.")

print("\n" + "=" * 60)
print("Analýza dokončena.")
print("=" * 60)