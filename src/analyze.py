"""Stage 4: comparative analysis. Reads results/claims_verified.csv and
results/incident_table.csv (made by build_coding_table.py) and writes tables
(results/tables/*.csv|tex), figures (results/figures/*.pdf|png) and results/summary.json.

Counting unit is the INCIDENT (an incident either reports a category or not).
Service-to-workflow cells are co-reports within an incident, not causal links.
"""
import json
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from coding_io import DIMENSIONS
from common import RESULTS, ROOT, SCREEN

TAB, FIG = RESULTS / "tables", RESULTS / "figures"

SERVICE_GROUP = {
    "ehr_records": "EHR / clinical records", "legacy_ehr": "EHR / clinical records",
    "network_it_general": "General IT / network", "unspecified_it": "General IT / network",
    "servers_clinical_data": "General IT / network", "clinical_systems": "General IT / network",
    "data_archive": "General IT / network", "medical_equipment_software": "General IT / network",
    "imaging_radiology": "Imaging / radiology",
    "phone_communication": "Phone / email", "email": "Phone / email",
    "patient_portal": "Patient portal / website", "website": "Patient portal / website",
    "billing_admin_email": "Billing / admin systems",
    "emergency_department": "Emergency department", "pharmacy": "Pharmacy",
    "scheduling": "Scheduling", "clinical_applications": "Clinical applications",
    "active_ehr_network": "Active EHR / network",
}
EFFECT_GROUP = {
    "ed_diversion": "ED diversion / closure",
    "appointment_cancellation_rescheduling": "Appointments / procedures cancelled or delayed",
    "surgery_procedure_postponement": "Appointments / procedures cancelled or delayed",
    "procedure_delay": "Appointments / procedures cancelled or delayed",
    "elective_outpatient_reduced": "Appointments / procedures cancelled or delayed",
    "service_delayed": "Appointments / procedures cancelled or delayed",
    "treatment_interruption": "Appointments / procedures cancelled or delayed",
    "practice_closure": "Practice / clinic closure", "clinic_closure": "Practice / clinic closure",
    "care_continued_with_restrictions": "Care continued with restrictions",
    "communication_disruption": "Communication disruption",
    "unspecified_service_disruption": "Unspecified disruption",
    "patient_care_duty_disrupted": "Unspecified disruption",
    "data_loss": "Data loss / lost records",
}
WORK_GROUP = {
    "paper_records": "Paper / offline records", "offline_records_backups": "Paper / offline records",
    "emergency_procedures": "Downtime procedures (unspecified)",
    "unspecified_emergency_procedures": "Downtime procedures (unspecified)",
    "downtime_procedures": "Downtime procedures (unspecified)",
    "downtime_procedures_prepared_not_used": "Downtime procedures (unspecified)",
    "patient_diversion": "Divert / refer patients elsewhere",
    "emergency_referral_to_other_providers": "Divert / refer patients elsewhere",
    "alternative_phone_numbers": "Alternative communication channels", "analog_phones": "Alternative communication channels",
    "voicemail_transcription": "Alternative communication channels", "online_scheduling_platform": "Alternative communication channels",
    "patient_carried_information": "Patient-side steps", "patient_rebooking": "Patient-side steps",
    "restore_from_backups": "Restore from backups",
}
MILESTONE_TYPE = {
    "technical_restoration": "Technical restoration", "technical_restoration_partial": "Technical restoration",
    "system_rebuild_replacement": "Rebuild / replacement under way",
    "operations_resumed": "Operations resumed", "operations_resumed_partial": "Operations resumed",
    "operations_resumed_full": "Operations resumed",
    "continuing_limitation": "Continuing limitation",
}


def save(df, name, caption=None, index=True):
    TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB / f"{name}.csv", index=index)
    return df


def incident_matrix(rep, dim, mapping, rows_by=None):
    d = rep[rep.dimension == dim].copy()
    d["group"] = d.category.map(mapping)
    return d.dropna(subset=["group"]).drop_duplicates(["incident_id", "group"])


def main():
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    cl = pd.read_csv(RESULTS / "claims_verified.csv", dtype=str, keep_default_na=False)
    inc = pd.read_csv(RESULTS / "incident_table.csv", dtype=str, keep_default_na=False)
    ids = list(inc.incident_id)
    rep = cl[cl.status == "reported"]
    ab = cl[cl.status == "reported_absent"]

    # ---- T1 screening summary
    sc = pd.read_csv(SCREEN / "screening.csv", dtype=str)
    t1 = (sc[sc.decision == "exclude"].groupby("reason_code").size().sort_values(ascending=False).rename("records").to_frame())
    save(t1, "T1_exclusion_reasons")

    # ---- T3 service -> effect, T4 service -> workaround (incident-level co-reports)
    sv = incident_matrix(rep, "service_affected", SERVICE_GROUP)
    ef = incident_matrix(rep, "operational_effect", EFFECT_GROUP)
    wk = incident_matrix(rep, "workaround", WORK_GROUP)

    def cross(a, b):
        m = a[["incident_id", "group"]].merge(b[["incident_id", "group"]], on="incident_id", suffixes=("_s", "_o"))
        ct = pd.crosstab(m.group_s, m.group_o)
        n = a.groupby("group").incident_id.nunique().rename("n_incidents")
        return n.to_frame().join(ct, how="left").fillna(0).astype(int).sort_values("n_incidents", ascending=False)

    t3, t4 = save(cross(sv, ef), "T3_service_to_effect"), save(cross(sv, wk), "T4_service_to_workaround")

    # ---- T5 recovery milestones: type reported per incident + first report lag
    ms = rep[rep.dimension == "recovery_milestone"].copy()
    ms["mtype"] = ms.category.map(MILESTONE_TYPE)
    inc_date = dict(zip(inc.incident_id, inc.incident_date))
    ms["lag_days"] = [(date.fromisoformat(s) - date.fromisoformat(inc_date[i])).days if s else np.nan
                      for i, s in zip(ms.incident_id, ms.source_date)]
    t5 = pd.DataFrame(index=ids)
    for m in ["Technical restoration", "Operations resumed", "Continuing limitation", "Rebuild / replacement under way"]:
        t5[m] = ["yes" if ((ms.incident_id == i) & (ms.mtype == m)).any() else "not reported" for i in ids]
    save(t5, "T5_recovery_milestones_by_incident")
    save(ms[["incident_id", "category", "mtype", "source_date", "lag_days", "supporting_text", "source_url"]], "T5b_recovery_claims")

    # ---- T6 reported absent
    save(ab[["incident_id", "dimension", "category", "evidence_type", "supporting_text", "source_url"]], "T6_reported_absent", index=False)

    # ---- dimension-status grid
    grid = pd.DataFrame(index=ids, columns=DIMENSIONS, dtype=object)
    for i in ids:
        for d in DIMENSIONS:
            s = set(cl[(cl.incident_id == i) & (cl.dimension == d)].status)
            grid.loc[i, d] = ("reported_and_absent" if {"reported", "reported_absent"} <= s else
                              "reported" if "reported" in s else
                              "reported_absent" if "reported_absent" in s else "not_reported")
    save(grid, "grid_status")

    # ---- evidence types and ransomware basis
    et = rep.drop_duplicates(["incident_id", "dimension", "category"]).evidence_type.value_counts().rename("claims").to_frame()
    save(et, "T7_evidence_types")
    save(inc.ransomware_basis.value_counts().rename("incidents").to_frame(), "T8_ransomware_basis")
    src_n = inc.n_sources.astype(int)

    # ---- T9 comparison with the dataset's own broad labels
    raw = pd.read_csv(ROOT / "data" / "raw" / "incidents.csv", dtype=str, keep_default_na=False)
    sel = pd.read_csv(ROOT / "data" / "selected_incidents.csv", dtype=str).merge(raw, on="uuid")
    sel = sel.set_index("incident_id").loc[ids]
    flag = lambda col: sel[col].eq("True")
    has = lambda dim, groups, mp: set(incident_matrix(rep, dim, mp).query("group in @groups").incident_id)
    ours = {
        "Manual operation / paper": has("workaround", ["Paper / offline records"], WORK_GROUP),
        "Service diversion": has("operational_effect", ["ED diversion / closure"], EFFECT_GROUP)
                              | has("workaround", ["Divert / refer patients elsewhere"], WORK_GROUP),
        "Patient-care disruption": has("operational_effect", ["ED diversion / closure", "Practice / clinic closure",
                                       "Appointments / procedures cancelled or delayed"], EFFECT_GROUP),
        "Recovery (any milestone)": set(ms[ms.mtype.isin(["Technical restoration", "Operations resumed"])].incident_id),
    }
    theirs = {
        "Manual operation / paper": set(sel.index[flag("impact.category.Operational Impact.Manual Operation")]),
        "Service diversion": set(sel.index[flag("impact.category.Operational Impact.Service Diversion")]),
        "Patient-care disruption": set(sel.index[flag("impact.category.Personal or Societal Impact.Patient Care Disruption")]),
        "Recovery (any milestone)": set(sel.index[(sel["timeline.Partial Recovery"] != "") | (sel["timeline.Full Recovery"] != "")]),
    }
    rows = []
    for k in ours:
        o, t = ours[k], theirs[k]
        rows.append({"attribute": k, "both": len(o & t), "dataset_only": len(t - o), "verified_only": len(o - t),
                     "neither": len(ids) - len(o | t), "dataset_only_ids": " ".join(sorted(t - o)),
                     "verified_only_ids": " ".join(sorted(o - t))})
    t9 = save(pd.DataFrame(rows).set_index("attribute"), "T9_dataset_comparison")

    # ---- figures
    colors = {"reported": "#2a6f97", "reported_and_absent": "#7b5ea7", "reported_absent": "#e9a03b", "not_reported": "#d9d9d9"}
    labels = {"reported": "Reported", "reported_and_absent": "Reported + reported absent",
              "reported_absent": "Reported absent only", "not_reported": "Not reported"}
    fig, ax = plt.subplots(figsize=(5.6, 6.2))
    for r, i in enumerate(ids):
        for c, d in enumerate(DIMENSIONS):
            ax.add_patch(plt.Rectangle((c, r), 0.94, 0.9, color=colors[grid.loc[i, d]]))
    ax.set_xlim(0, 4); ax.set_ylim(len(ids), 0)
    ax.set_xticks([c + 0.47 for c in range(4)])
    ax.set_xticklabels(["Service\naffected", "Operational\neffect", "Workaround", "Recovery\nmilestone"], fontsize=8)
    ax.xaxis.tick_top()
    short = {"H20-1": "Saint Francis", "H20-2": "Sky Lakes", "H20-3": "Brookside Surgery", "H20-4": "Dickinson County",
             "H20-5": "Valley Health", "H20-6": "Samaritan", "H21-1": "Spine & Disc", "H21-2": "Suncoast Skin",
             "H21-3": "Barlow Respiratory", "H21-4": "Witting Hospital", "H21-5": "Victory Health", "H21-6": "Altona Clinic",
             "H22-1": "Coastal Cardiology", "H22-2": "Virginia Mason Franc.", "H22-3": "Colosseum Dental",
             "H22-4": "OakBend", "H22-5": "Yuma Regional", "H22-6": "Les Bluets", "H23-1": "Tallahassee Mem.",
             "H23-2": "Manchester/Rockville", "H23-3": "Fallon Ambulance", "H23-4": "KHO (Germany)",
             "H23-5": "Proliance Surgeons", "H23-6": "Michael Garron"}
    ax.set_yticks([r + 0.45 for r in range(len(ids))])
    ax.set_yticklabels([f"{i} {short[i]}" for i in ids], fontsize=7)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=colors[k]) for k in colors], labels=[labels[k] for k in colors],
              loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_reporting_grid.pdf"); fig.savefig(FIG / "fig1_reporting_grid.png", dpi=200); plt.close(fig)

    tc = {"Technical restoration": "#2a6f97", "Operations resumed": "#3a9d5d", "Continuing limitation": "#c0504d",
          "Rebuild / replacement under way": "#8c6bb1"}
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    order = [i for i in ids if (ms.incident_id == i).any()]
    for r, i in enumerate(order):
        for m, g in ms[ms.incident_id == i].groupby("mtype"):
            ax.scatter(g.lag_days, [r] * len(g), s=36, color=tc[m], label=m, zorder=3)
        ax.axhline(r, color="#eeeeee", zorder=1, lw=0.8)
    h, l = ax.get_legend_handles_labels(); u = dict(zip(l, h))
    ax.legend(u.values(), u.keys(), fontsize=7, frameon=False, loc="lower right")
    ax.set_yticks(range(len(order))); ax.set_yticklabels(order, fontsize=7); ax.invert_yaxis()
    ax.set_xlabel("Days from dataset incident date to publication of the report", fontsize=8)
    ax.tick_params(axis="x", labelsize=7)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig2_recovery_lag.pdf"); fig.savefig(FIG / "fig2_recovery_lag.png", dpi=200); plt.close(fig)

    ex = sc[sc.decision == "exclude"].reason_code.value_counts()
    fig, ax = plt.subplots(figsize=(5.0, 2.6))
    ax.barh(ex.index[::-1], ex.values[::-1], color="#2a6f97")
    for y, v in enumerate(ex.values[::-1]): ax.text(v + 0.1, y, str(v), va="center", fontsize=7)
    ax.tick_params(labelsize=7); ax.set_xlabel("Records passed over", fontsize=8)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(FIG / "fig3_exclusions.pdf"); fig.savefig(FIG / "fig3_exclusions.png", dpi=200); plt.close(fig)

    # ---- summary numbers used in the report
    def n_inc(dim, status):
        return int((grid[dim] == status).sum())
    summ = {
        "n_incidents": len(ids), "records_walked": int(len(sc)), "records_excluded": int((sc.decision == "exclude").sum()),
        "grid": {d: {s: n_inc(d, s) for s in colors} for d in DIMENSIONS},
        "sources_per_incident": {"median": float(src_n.median()), "min": int(src_n.min()), "max": int(src_n.max()),
                                 "single_source": int((src_n == 1).sum())},
        "claims_total": int(len(cl)), "claims_reported": int(len(rep)), "claims_absent": int(len(ab)),
        "milestone_types": {m: int((t5[m] == "yes").sum()) for m in t5.columns},
        "both_tech_and_ops": int(((t5["Technical restoration"] == "yes") & (t5["Operations resumed"] == "yes")).sum()),
        "all_four_dims_reported": int(grid.isin(["reported", "reported_and_absent"]).all(axis=1).sum()),
        "anecdotal_claims": int(rep[rep.evidence_type.isin(["patient_anecdote", "social_media_claim"])].shape[0]),
        "basis": inc.ransomware_basis.value_counts().to_dict(),
        "med_lag_first_milestone": float(ms.groupby("incident_id").lag_days.min().median()) if len(ms) else None,
    }
    (RESULTS / "summary.json").write_text(json.dumps(summ, indent=2))

    # latex fragments
    def tex(df, name, **kw):
        (TAB / f"{name}.tex").write_text(df.to_latex(escape=True, **kw))
    tex(t3, "T3_service_to_effect"); tex(t4, "T4_service_to_workaround")
    print(t9.to_string())
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
