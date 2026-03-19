import pandas as pd

# =============================================================================
# ÚLOHA 1 – Načtení a první analýza
# =============================================================================
print("=" * 60)
print("ÚLOHA 1 – Načtení a první analýza")
print("=" * 60)

df = pd.read_csv("physics_solar_panel_lab_dataset.csv")

print("\nPrvních 5 řádků:")
print(df.head())

print("\nZákladní informace (info):")
df.info()

print(f"\nPočet řádků: {df.shape[0]}")
print(f"Počet sloupců: {df.shape[1]}")

print("\nProblematické sloupce:")
print("  - lamp_distance_cm : obsahuje nečíselné hodnoty → datový typ object")
print("  - temperature_c    : obsahuje nečíselné hodnoty → datový typ object")
print("  - voltage_v        : obsahuje nečíselné hodnoty → datový typ object")
print("  - current_a        : obsahuje nečíselné hodnoty → datový typ object")
print("  - timestamp        : řetězec, nikoliv datetime")
print("  - weather, room    : překlepy a extra mezery")

# =============================================================================
# ÚLOHA 2 – Čištění dat
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 2 – Čištění dat")
print("=" * 60)

# --- 2a) Oprava datových typů ---
df["lamp_distance_cm"] = pd.to_numeric(df["lamp_distance_cm"], errors="coerce")
df["temperature_c"]    = pd.to_numeric(df["temperature_c"],    errors="coerce")
df["voltage_v"]        = pd.to_numeric(df["voltage_v"],        errors="coerce")
df["current_a"]        = pd.to_numeric(df["current_a"],        errors="coerce")
df["timestamp"]        = pd.to_datetime(df["timestamp"],       errors="coerce")

print("\nPo opravě datových typů:")
df.info()

# --- 2b) Nesmyslné/záporné hodnoty ---
before = len(df)

# Záporná vzdálenost lampy
mask_neg_dist = df["lamp_distance_cm"] < 0
print(f"\nZáporná lamp_distance_cm: {mask_neg_dist.sum()} řádků → odstraněno")
df = df[~mask_neg_dist]

# Úhel > 90°
mask_angle = df["angle_deg"] > 90
print(f"Úhel > 90°: {mask_angle.sum()} řádků → odstraněno")
df = df[~mask_angle]

# Záporný výkon
mask_neg_power = df["power_w"] < 0
print(f"Záporný výkon: {mask_neg_power.sum()} řádků → odstraněno")
df = df[~mask_neg_power]

# Nereálné napětí (> 10 V pro malý solární panel)
mask_voltage = df["voltage_v"] > 10
print(f"Nereálné napětí (>10 V): {mask_voltage.sum()} řádků → odstraněno")
df = df[~mask_voltage]

# Nereálná teplota (> 80 °C)
mask_temp = df["temperature_c"] > 80
print(f"Nereálná teplota (>80 °C): {mask_temp.sum()} řádků → odstraněno")
df = df[~mask_temp]

print(f"\nCelkem odstraněno řádků kvůli nesmyslným hodnotám: {before - len(df)}")

# --- 2c) Chybějící hodnoty ---
print(f"\nChybějící hodnoty před čištěním:\n{df.isnull().sum()}")

# Řádky kde chybí klíčové měřicí sloupce – odstraníme
key_cols = ["voltage_v", "current_a", "power_w", "light_intensity_lux", "timestamp"]
before2 = len(df)
df = df.dropna(subset=key_cols)
print(f"\nOdstraněno řádků s chybějícími klíčovými hodnotami: {before2 - len(df)}")

# room a weather – doplníme "unknown" (nelze odvodit)
df["room"]    = df["room"].fillna("unknown")
df["weather"] = df["weather"].fillna("unknown")

# temperature_c – doplníme mediánem (pro zachování dat)
median_temp = df["temperature_c"].median()
df["temperature_c"] = df["temperature_c"].fillna(median_temp)

# --- 2d) Duplicity ---
dup_count = df.duplicated().sum()
print(f"\nDuplicitní řádky: {dup_count} → odstraněno")
df = df.drop_duplicates()

# --- 2e) Sjednocení textových hodnot ---
# weather
weather_map = {
    "suny":           "sunny",
    "sunny ":         "sunny",
    " cloudy":        "cloudy",
    "partly-cloudy ": "partly-cloudy",
    " indoor-lamp":   "indoor-lamp",
    "indoor lamp":    "indoor-lamp",
    "unknown":        "unknown",
}
df["weather"] = df["weather"].str.strip()
df["weather"] = df["weather"].replace(weather_map)

# room
room_map = {
    "Roof ": "Roof",
    "lab-1": "Lab-1",
}
df["room"] = df["room"].str.strip()
df["room"] = df["room"].replace(room_map)

print(f"\nWeather po čištění: {sorted(df['weather'].unique())}")
print(f"Room po čištění:    {sorted(df['room'].unique())}")

print(f"\nFinální počet řádků po čištění: {len(df)}")

# =============================================================================
# ÚLOHA 3 – Vytvoření nových veličin
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 3 – Vytvoření nových veličin")
print("=" * 60)

df["power_calc"] = df["voltage_v"] * df["current_a"]

rozdil = (df["power_calc"] - df["power_w"]).abs()
print(f"\nPorovnání power_calc vs power_w:")
print(f"  Průměrný absolutní rozdíl: {rozdil.mean():.4f} W")
print(f"  Max absolutní rozdíl:      {rozdil.max():.4f} W")
print(f"  Shoda do 0.01 W:           {(rozdil < 0.01).sum()} / {len(df)} řádků")
print("\nZávěr: Hodnoty se liší kvůli zaokrouhlení při záznamu a případným měřicím chybám.")

# =============================================================================
# ÚLOHA 4 – Vliv úhlu
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 4 – Vliv úhlu na výkon")
print("=" * 60)

angle_power = (
    df.groupby("angle_deg")["power_w"]
    .mean()
    .reset_index()
    .rename(columns={"power_w": "avg_power_w"})
    .sort_values("angle_deg")
)
print(angle_power.to_string(index=False))

print("\nZávěr: Výkon roste s úhlem do určitého maxima (kolem 30–45°),")
print("       pak klesá. Odpovídá fyzikálnímu zákonu: P ∝ cos(θ), kde θ je")
print("       úhel od kolmice na světelný paprsek.")

# =============================================================================
# ÚLOHA 5 – Vliv intenzity světla
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 5 – Vliv intenzity světla")
print("=" * 60)

corr = df["light_intensity_lux"].corr(df["power_w"])
print(f"\nKorelace light_intensity_lux vs power_w: {corr:.4f}")

# Korelace pro indoor a outdoor zvlášť
corr_in  = df[df["weather"] == "indoor-lamp"][["light_intensity_lux", "power_w"]].corr().iloc[0, 1]
corr_out = df[df["weather"] != "indoor-lamp"][["light_intensity_lux", "power_w"]].corr().iloc[0, 1]
print(f"  Korelace indoor:  {corr_in:.4f}")
print(f"  Korelace outdoor: {corr_out:.4f}")

print("\nZávěr: Korelace je středně silná až silná. Závislost není čistě lineární,")
print("       protože panel má nasycenou hodnotu (Voc), nad kterou napětí neroste.")

# =============================================================================
# ÚLOHA 6 – Porovnání prostředí
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 6 – Porovnání prostředí")
print("=" * 60)

env_power = (
    df.groupby("weather")["power_w"]
    .agg(["mean", "median", "count"])
    .rename(columns={"mean": "avg_power_w", "median": "med_power_w", "count": "n"})
    .sort_values("avg_power_w", ascending=False)
)
print(env_power)

print("\nZávěr: Venkovní podmínky (sunny, partly-cloudy) dávají výrazně vyšší výkon")
print("       než laboratoř. Slunce nabízí mnohem vyšší intenzitu světla (~100 000 lux)")
print("       oproti lampám (~1 000–5 000 lux).")

# =============================================================================
# ÚLOHA 7 – Nejlepší podmínky
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 7 – Nejlepší podmínky")
print("=" * 60)

best = df.nlargest(5, "power_w")[["panel_id", "angle_deg", "weather", "room",
                                   "light_intensity_lux", "power_w"]]
print(best.to_string(index=False))

# Nejlepší kombinace průměrně
best_combo = (
    df.groupby(["panel_id", "angle_deg", "weather"])["power_w"]
    .mean()
    .reset_index()
    .nlargest(5, "power_w")
)
print("\nNejlepší průměrné kombinace:")
print(best_combo.to_string(index=False))
print("\nZávěr: Nejvyšší výkon má SP-101 nebo SP-102 venku (sunny), úhel ~30–45°.")

# =============================================================================
# ÚLOHA 8 – Detekce anomálií
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 8 – Detekce anomálií")
print("=" * 60)

# IQR metoda pro power_w
Q1_p = df["power_w"].quantile(0.25)
Q3_p = df["power_w"].quantile(0.75)
IQR_p = Q3_p - Q1_p
outliers_power = df[(df["power_w"] < Q1_p - 1.5 * IQR_p) | (df["power_w"] > Q3_p + 1.5 * IQR_p)]

Q1_l = df["light_intensity_lux"].quantile(0.25)
Q3_l = df["light_intensity_lux"].quantile(0.75)
IQR_l = Q3_l - Q1_l
outliers_lux = df[(df["light_intensity_lux"] < Q1_l - 1.5 * IQR_l) |
                  (df["light_intensity_lux"] > Q3_l + 1.5 * IQR_l)]

print(f"\nAnomálie ve výkonu (IQR metoda): {len(outliers_power)} řádků")
print(outliers_power[["measurement_id", "panel_id", "weather", "power_w", "light_intensity_lux"]].to_string(index=False))

print(f"\nAnomálie v intenzitě světla: {len(outliers_lux)} řádků")
print(f"  Max lux v datasetu: {df['light_intensity_lux'].max():.1f}")

print("\nZávěr: Vysoké hodnoty lux (~100 000+) jsou reálné pro přímé sluneční záření.")
print("       Extrémní výkony odpovídají optimálním podmínkám (sunny + správný úhel) – nejde o chyby.")

# =============================================================================
# ÚLOHA 9 – Vlastní analýza: Vliv teploty na výkon
# =============================================================================
print("\n" + "=" * 60)
print("ÚLOHA 9 – Vlastní analýza: Vliv teploty na výkon")
print("=" * 60)

# Rozděl teplotu do skupin
df["temp_group"] = pd.cut(df["temperature_c"], bins=[0, 20, 25, 30, 35, 100],
                           labels=["<20°C", "20–25°C", "25–30°C", "30–35°C", ">35°C"])

temp_power = (
    df.groupby("temp_group", observed=True)["power_w"]
    .agg(["mean", "count"])
    .rename(columns={"mean": "avg_power_w", "count": "n"})
)
print("\nPrůměrný výkon podle teplotní skupiny:")
print(temp_power)

corr_temp = df["temperature_c"].corr(df["power_w"])
print(f"\nKorelace teplota vs výkon: {corr_temp:.4f}")

print("\nZávěr: Vyšší teplota mírně snižuje výkon solárního panelu.")
print("       Křemíkové články ztrácejí účinnost při vyšší teplotě (~0.4%/°C),")
print("       ale v tomto datasetu je vliv malý, protože venkovní měření mají")
print("       zároveň vyšší intenzitu světla – oba efekty se překrývají.")

print("\n" + "=" * 60)
print("Analýza dokončena.")
print("=" * 60)