import csv
import pandas as pd


def load_survey_from_csv(file_source):
    point_ids = []
    existing_elevs = []
    design_elevs = []

    if isinstance(file_source, str):
        file_obj = open(file_source, mode="r", newline="")
        should_close = True
    else:
        file_obj = file_source
        should_close = False

    try:
        reader = csv.reader(file_obj)
        next(reader)  # Skip header row
        for row in reader:
            if not row:
                continue
            point_ids.append(row[0].strip())
            existing_elevs.append(float(row[3]))
            design_elevs.append(float(row[4]))
    finally:
        if should_close:
            file_obj.close()

    return point_ids, existing_elevs, design_elevs


def load_survey_from_excel(file_source):
    df = pd.read_excel(file_source, engine="openpyxl")
    point_ids = df.iloc[:, 0].astype(str).str.strip().tolist()
    existing_elevs = df.iloc[:, 3].astype(float).tolist()
    design_elevs = df.iloc[:, 4].astype(float).tolist()
    return point_ids, existing_elevs, design_elevs


def evaluate_design_surface(existing_elevs, design_elevs, cell_area, cut_rate, fill_rate):
    total_cut_vol = 0.00
    total_fill_vol = 0.00

    for existing_z, design_z in zip(existing_elevs, design_elevs):
        if existing_z > design_z:
            cut_volume = (existing_z - design_z) * cell_area
            total_cut_vol += cut_volume
        elif existing_z < design_z:
            fill_volume = (design_z - existing_z) * cell_area
            total_fill_vol += fill_volume

    total_cut_cost = total_cut_vol * cut_rate
    total_fill_cost = total_fill_vol * fill_rate
    total_cost = total_cut_cost + total_fill_cost
    net_balance = total_cut_vol - total_fill_vol

    return total_cut_vol, total_fill_vol, net_balance, total_cut_cost, total_fill_cost, total_cost


def shifted_elevations(design_elevs, dz):
    shifted = []
    for z in design_elevs:
        shifted.append(round(z + dz, 4))
    return shifted


def optimise_vertical_shift(existing_elevs, design_elevs, cell_area, cut_rate, fill_rate, total_baseline_cost):
    current_dz = -3.00
    max_shift = 3.00
    step = 0.1

    max_saved = -999999999.0
    best_dz = 0.00
    best_net_bal = 0.00

    shifts_tested = []
    costs_tested = []

    while current_dz <= max_shift:
        dz_clean = round(current_dz, 2)
        shifted_list = shifted_elevations(design_elevs, dz_clean)

        s_cut_vol, s_fill_vol, s_net_bal, s_cut_cost, s_fill_cost, s_tot_cost = evaluate_design_surface(
            existing_elevs, shifted_list, cell_area, cut_rate, fill_rate
        )

        shifts_tested.append(dz_clean)
        costs_tested.append(round(s_tot_cost, 2))

        amount_saved = total_baseline_cost - s_tot_cost
        if amount_saved > max_saved:
            max_saved = amount_saved
            best_dz = dz_clean
            best_net_bal = s_net_bal

        current_dz = round(current_dz + step, 2)

    return best_dz, max_saved, best_net_bal, shifts_tested, costs_tested
