import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

st.set_page_config(page_title="Data Reconciliation Tool", layout="wide")

# --------------------------------------------------
# Styling
# --------------------------------------------------
# --------------------------------------------------
# Styling (Enterprise Theme)
# --------------------------------------------------
st.markdown("""
<style>

/* Main App Background */
.stApp {
    background-color: #F4F6F9;
}

/* Header Title */
.main-title {
    font-size: 46px;
    font-weight: 700;
    color: #1F4E79;
    margin-bottom: 5px;
}

/* Subtitle */
.sub-title {
    font-size: 18px;
    color: #5A6A7A;
    margin-top: -5px;
}

/* Section Headers */
.section-header {
    font-size:22px;
    font-weight:600;
    margin-top:40px;
    margin-bottom:15px;
    color:#1F4E79;
}

/* File uploader box styling */
div[data-testid="stFileUploader"] {
    background-color: #FFFFFF;
    border: 1px solid #D6DCE5;
    padding: 20px;
    border-radius: 10px;
}

/* Selectbox styling */
div[data-baseweb="select"] {
    background-color: #FFFFFF;
    border-radius: 8px;
}

/* Primary Buttons */
.stButton>button {
    background-color: #1F4E79;
    color: white;
    font-weight: 600;
    border-radius: 8px;
    padding: 10px 25px;
    border: none;
}

.stButton>button:hover {
    background-color: #163B5C;
    color: white;
}

/* Download Button */
.stDownloadButton>button {
    background-color: #1F4E79;
    color: white;
    font-weight: 600;
    border-radius: 8px;
    padding: 10px 25px;
    border: none;
}

.stDownloadButton>button:hover {
    background-color: #163B5C;
    color: white;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: #1F4E79 !important;
    border-bottom: 3px solid #1F4E79 !important;
}

</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# Header
# --------------------------------------------------
col_logo, col_title = st.columns([1.5, 8])

with col_logo:
    st.image("logo.png", width=170)

with col_title:
    st.markdown("""
        <div class="main-title">Data Reconciliation Tool</div>
        <div class="sub-title">Enterprise Data Validation & Comparison Dashboard</div>
        <hr style='border:1.5px solid #1F4E79; margin-top:15px;'>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# --------------------------------------------------
# Upload Section
# --------------------------------------------------
st.markdown('<div class="section-header">Upload Files</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    source_file = st.file_uploader("Upload Source File", type=["xlsx"])

with col2:
    target_file = st.file_uploader("Upload Target File", type=["xlsx"])

# --------------------------------------------------
# Sheet Selection
# --------------------------------------------------
if source_file and target_file:

    source_sheets = pd.ExcelFile(source_file).sheet_names
    target_sheets = pd.ExcelFile(target_file).sheet_names

    col3, col4 = st.columns(2)

    with col3:
        source_sheet = st.selectbox("Select Source Sheet", source_sheets)

    with col4:
        target_sheet = st.selectbox("Select Target Sheet", target_sheets)

    if st.button("Validate"):

        source_df = pd.read_excel(source_file, sheet_name=source_sheet, dtype=str)
        target_df = pd.read_excel(target_file, sheet_name=target_sheet, dtype=str)

        st.session_state.source_df = source_df
        st.session_state.target_df = target_df

        headers = source_df.columns.tolist()

        mapping_df = pd.DataFrame({
            "Type": ["Data"] * len(headers),
            "Source Data Field": headers,
            "Target Data Field": headers,
            "Enable": ["Y"] * len(headers),
            "Order By": ["N"] * len(headers)
        })

        st.session_state.mapping_df = mapping_df.reset_index(drop=True)
        st.session_state.mapping_editor_df = st.session_state.mapping_df.copy()
        if "mapping_editor" in st.session_state:
            del st.session_state["mapping_editor"]

# --------------------------------------------------
# Mapping Section
# --------------------------------------------------
# --------------------------------------------------
# Mapping Section (FINAL STABLE + SAFE)
# --------------------------------------------------
def _normalize_mapping_df(df):
    clean_df = df.copy().reset_index(drop=True)
    for col in ["Type", "Enable", "Order By", "Source Data Field", "Target Data Field"]:
        if col in clean_df.columns:
            clean_df[col] = clean_df[col].astype(str).str.strip()
    return clean_df


def _apply_mapping_editor_changes():
    if "mapping_editor_df" not in st.session_state:
        return

    working_df = st.session_state.mapping_editor_df.copy()
    editor_state = st.session_state.get("mapping_editor", {})
    edited_rows = editor_state.get("edited_rows", {})

    for row_idx, changes in edited_rows.items():
        i = int(row_idx)
        if not (0 <= i < len(working_df)):
            continue
        for col_name, value in changes.items():
            if col_name in working_df.columns:
                working_df.at[i, col_name] = value

    working_df = _normalize_mapping_df(working_df)
    st.session_state.mapping_editor_df = working_df
    st.session_state.mapping_df = working_df.copy()


if "mapping_df" in st.session_state:

    st.markdown('<div class="section-header">Column Mapping</div>', unsafe_allow_html=True)

    if "mapping_editor_df" not in st.session_state:
        st.session_state.mapping_editor_df = st.session_state.mapping_df.copy().reset_index(drop=True)

    edited_mapping = st.data_editor(
        st.session_state.mapping_editor_df,
        key="mapping_editor",
        use_container_width=True,
        num_rows="fixed",
        hide_index=True,
        on_change=_apply_mapping_editor_changes,
        column_config={
            "Type": st.column_config.SelectboxColumn(options=["Primary","Data"]),
            "Enable": st.column_config.SelectboxColumn(options=["Y","N"]),
            "Order By": st.column_config.SelectboxColumn(options=["Y","N"])
        }
    )

    # Fallback sync for initial render / full rerun cases.
    latest_mapping = _normalize_mapping_df(edited_mapping)
    st.session_state.mapping_editor_df = latest_mapping
    st.session_state.mapping_df = latest_mapping.copy()

    # --------------------------------------------------
    # Submit
    # --------------------------------------------------
    if st.button("Submit"):

        mapping_df = st.session_state.mapping_df.copy()

        source_df = st.session_state.source_df.copy()
        target_df = st.session_state.target_df.copy()

        # SAFE CHECK
        if "Enable" not in mapping_df.columns:
            st.error("Mapping table corrupted. Please click Validate again.")
            st.stop()

        enabled_cols = mapping_df[mapping_df["Enable"] == "Y"]

        primary_cols = enabled_cols[
            enabled_cols["Type"] == "Primary"
        ]["Source Data Field"].tolist()

        if len(primary_cols) == 0:
            st.error("Select at least one Primary column")
            st.stop()

        # Order By
        order_cols = enabled_cols[
            enabled_cols["Order By"] == "Y"
        ]["Source Data Field"].tolist()

        if order_cols:
            source_df = source_df.sort_values(by=order_cols)
            target_df = target_df.sort_values(by=order_cols)

        # Merge
        merged_df = pd.merge(
            source_df,
            target_df,
            on=primary_cols,
            how="outer",
            suffixes=("_Source", "_Target"),
            indicator=True
        )

        # Compare
        for _, row in enabled_cols.iterrows():

            col = row["Source Data Field"]
            src = col + "_Source"
            tgt = col + "_Target"

            if src in merged_df.columns and tgt in merged_df.columns:
                merged_df[col + "_Diff"] = np.where(
                    merged_df[src] == merged_df[tgt],
                    "Matching",
                    "Not Matching"
                )

        # Reorder
        final_cols = []

        for col in enabled_cols["Source Data Field"]:
            if col + "_Source" in merged_df.columns:
                final_cols.append(col + "_Source")
            if col + "_Target" in merged_df.columns:
                final_cols.append(col + "_Target")
            if col + "_Diff" in merged_df.columns:
                final_cols.append(col + "_Diff")

        final_cols.append("_merge")

        merged_df = merged_df[final_cols]

        st.session_state.merged_df = merged_df
        

# --------------------------------------------------
# OUTPUT SECTION
# --------------------------------------------------
if "merged_df" in st.session_state:

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
        [
            "Source Extract",
            "Target Extract",
            "Detailed Comparison",
            "Summary",
            "Column-wise Summary",
            "Detailed Summary"
        ]
    )

    merged_df = st.session_state.merged_df
    diff_cols = [c for c in merged_df.columns if c.endswith("_Diff")]
    merged_rows_df = merged_df[merged_df["_merge"] == "both"].copy()

    if diff_cols:
        merged_rows_df["Row_Status"] = np.where(
            (merged_rows_df[diff_cols] == "Matching").all(axis=1),
            "Matching",
            "Not Matching"
        )
    else:
        merged_rows_df["Row_Status"] = "Not Matching"

    # --------------------------------------------------
    # Source Extract
    # --------------------------------------------------
    with tab1:
        st.dataframe(st.session_state.source_df, use_container_width=True)

    # --------------------------------------------------
    # Target Extract
    # --------------------------------------------------
    with tab2:
        st.dataframe(st.session_state.target_df, use_container_width=True)

    # --------------------------------------------------
    # Detailed Comparison (Grouped Properly)
    # --------------------------------------------------
    with tab3:
        st.markdown("### Merged records based on Primary Key")

        # UI performance limit
        max_rows = 5000
        display_df = merged_rows_df

        if len(display_df) > max_rows:
            st.warning(f"Showing first {max_rows} rows for performance.")
            display_df = display_df.head(max_rows)

        # --------------------------------------------------
        # COLORING FUNCTION
        # --------------------------------------------------
        def highlight_status(val):
            if val == "Matching":
                return "background-color: #C6F6D5; color: green; font-weight: bold;"
            elif val == "Not Matching":
                return "background-color: #FED7D7; color: red; font-weight: bold;"
            return ""

        diff_columns = [c for c in display_df.columns if c.endswith("_Diff")]

        styled_df = display_df.style.applymap(
            highlight_status,
            subset=diff_columns + ["_merge"]
        )

        st.dataframe(styled_df, use_container_width=True)

        # --------------------------------------------------
        # SOURCE ONLY
        # --------------------------------------------------
        st.markdown("### Records Exclusive to Source")

        source_only = merged_df[merged_df["_merge"] == "left_only"]

        styled_source = source_only.head(5000).style.applymap(
            highlight_status,
            subset=["_merge"]
        )

        st.dataframe(styled_source, use_container_width=True)

        # --------------------------------------------------
        # TARGET ONLY
        # --------------------------------------------------
        st.markdown("### Records Exclusive to Target")

        target_only = merged_df[merged_df["_merge"] == "right_only"]

        styled_target = target_only.head(5000).style.applymap(
            highlight_status,
            subset=["_merge"]
        )

        st.dataframe(styled_target, use_container_width=True)

        # --------------------------------------------------
        # Download
        # --------------------------------------------------

        st.markdown("### Download Full Reconciliation Result")
        full_output = merged_df[merged_df["_merge"] == "both"].copy()
        def convert_df(df):
            return df.to_csv(index=False).encode("utf-8")
        csv = convert_df(full_output)
        st.download_button(
            label="Download Full Detailed Comparison (CSV)",
            data=csv,
            file_name="Detailed_Reconciliation_Output.csv",
            mime="text/csv"
        )

    # --------------------------------------------------
    # Summary (Excel Logic)
    # --------------------------------------------------
    with tab4:
        total_source = len(st.session_state.source_df)
        total_target = len(st.session_state.target_df)

        diff_cols = [c for c in merged_df.columns if c.endswith("_Diff")]

        # Rows present in both (merged rows)
        merged_rows = (merged_df["_merge"] == "both").sum()

        # Fully matching rows (all columns matching)
        fully_matching = (
            (merged_df["_merge"] == "both") &
            (merged_df[diff_cols] == "Matching").all(axis=1)
        ).sum()

        # Exclusive rows
        source_only = (merged_df["_merge"] == "left_only").sum()
        target_only = (merged_df["_merge"] == "right_only").sum()

        summary_df = pd.DataFrame({
            "Type":[
                "Total Number of Records",
                "Total Number of Matching records based on Primary Key(s)",
                "Total Number of Fully Matching Records",
                "Records Exclusive to Source",
                "Records Exclusive to Target"
            ],
            "Source":[
                total_source,
                merged_rows,
                fully_matching,
                source_only,
                0
            ],
            "Target":[
                total_target,
                merged_rows,
                fully_matching,
                0,
                target_only
            ],
            "Difference":[
                abs(total_source-total_target),
                0,
                merged_rows - fully_matching,
                source_only,
                target_only
            ]
        })

        st.dataframe(summary_df, use_container_width=True)

        st.markdown("### Overall Summary Graph")
        overall_chart_df = pd.DataFrame({
            "Dataset": ["Source", "Source", "Source", "Target", "Target", "Target"],
            "Metric": [
                "Total Number of Records",
                "Total Number of Matching Records",
                "Total Number of Unmatched Records",
                "Total Number of Records",
                "Total Number of Matching Records",
                "Total Number of Unmatched Records"
            ],
            "Count": [
                int(total_source),
                int(merged_rows),
                int(source_only),
                int(total_target),
                int(merged_rows),
                int(target_only)
            ]
        })

        overall_color_scale = alt.Scale(
            domain=[
                "Total Number of Records",
                "Total Number of Matching Records",
                "Total Number of Unmatched Records"
            ],
            range=["#4F81BD", "#F79646", "#4CAF50"]
        )

        overall_chart = (
            alt.Chart(overall_chart_df)
            .mark_bar()
            .encode(
                x=alt.X("Dataset:N", title=""),
                y=alt.Y("Count:Q", title="Count"),
                color=alt.Color("Metric:N", scale=overall_color_scale, title=""),
                xOffset="Metric:N",
                tooltip=["Dataset", "Metric", "Count"]
            )
            .properties(height=420, title="Overall Summary")
        )
        overall_labels = (
            alt.Chart(overall_chart_df)
            .mark_text(dy=-8, size=9, color="#111111")
            .encode(
                x=alt.X("Dataset:N", title=""),
                y=alt.Y("Count:Q", title="Count"),
                xOffset="Metric:N",
                text=alt.Text("Count:Q", format=",")
            )
        )
        st.altair_chart(overall_chart + overall_labels, use_container_width=True)

    with tab5:
        st.markdown("### Column-wise Summary")

        column_summary_rows = []

        for diff_col in diff_cols:
            field_name = diff_col.replace("_Diff", "")
            matching_count = (merged_rows_df[diff_col] == "Matching").sum()
            not_matching_count = (merged_rows_df[diff_col] == "Not Matching").sum()
            total_compared = matching_count + not_matching_count
            match_percentage = (
                round((matching_count / total_compared) * 100, 2)
                if total_compared > 0
                else 0.0
            )

            column_summary_rows.append({
                "Column": field_name,
                "Matching Records": int(matching_count),
                "Unmatched Records": int(not_matching_count),
                "Total Compared": int(total_compared),
                "Match %": match_percentage
            })

        column_summary_df = pd.DataFrame(column_summary_rows)

        if column_summary_df.empty:
            st.info("No comparable columns available for column-wise summary.")
        else:
            chart_df = column_summary_df.melt(
                id_vars=["Column"],
                value_vars=["Matching Records", "Unmatched Records"],
                var_name="Status",
                value_name="Count"
            )

            color_scale = alt.Scale(
                domain=["Matching Records", "Unmatched Records"],
                range=["#2E8B57", "#D9534F"]
            )

            column_chart = (
                alt.Chart(chart_df)
                .mark_bar()
                .encode(
                    x=alt.X("Column:N", sort=None, title="Column"),
                    y=alt.Y("Count:Q", title="Record Count"),
                    color=alt.Color("Status:N", scale=color_scale, title=""),
                    xOffset="Status:N",
                    tooltip=["Column", "Status", "Count"]
                )
                .properties(height=420, title="Column-wise Matching vs Unmatched")
            )

            column_labels = (
                alt.Chart(chart_df)
                .mark_text(dy=-8, size=8, color="#111111")
                .encode(
                    x=alt.X("Column:N", sort=None, title="Column"),
                    y=alt.Y("Count:Q", title="Record Count"),
                    xOffset="Status:N",
                    text=alt.Text("Count:Q", format=",")
                )
            )

            st.altair_chart(column_chart + column_labels, use_container_width=True)
            st.dataframe(column_summary_df, use_container_width=True)

    with tab6:
        st.markdown("### Detailed Summary")

        candidate_columns = [
            c.replace("_Source", "")
            for c in merged_rows_df.columns
            if c.endswith("_Source") and c.replace("_Source", "_Diff") in merged_rows_df.columns
        ]

        if not candidate_columns:
            st.info("No columns available for detailed summary.")
        else:
            pie_breakdown_col = st.selectbox(
                "PIE CHART FILTER - Select category column",
                candidate_columns,
                key="detailed_summary_second_column"
            )

            source_col = f"{pie_breakdown_col}_Source"
            target_col = f"{pie_breakdown_col}_Target"
            pie_df = merged_rows_df.copy()
            pie_df["Category"] = pie_df[source_col].fillna(pie_df[target_col]).fillna("Blank")

            category_values = sorted(pie_df["Category"].astype(str).unique().tolist())
            selected_category = st.selectbox(
                "Select category value",
                category_values,
                key="detailed_summary_second_value"
            )

            filtered_df = pie_df[pie_df["Category"].astype(str) == str(selected_category)]
            selected_diff_col = f"{pie_breakdown_col}_Diff"

            if selected_diff_col in filtered_df.columns:
                matching_value = int((filtered_df[selected_diff_col] == "Matching").sum())
                not_matching_value = int((filtered_df[selected_diff_col] == "Not Matching").sum())
            else:
                matching_value = 0
                not_matching_value = 0

            pie_summary_df = pd.DataFrame({
                "Status": ["Matching", "Not Matching"],
                "Count": [matching_value, not_matching_value]
            })

            st.dataframe(pie_summary_df, use_container_width=True)

            donut_chart = (
                alt.Chart(pie_summary_df)
                .mark_arc(innerRadius=80)
                .encode(
                    theta=alt.Theta("Count:Q"),
                    color=alt.Color(
                        "Status:N",
                        scale=alt.Scale(
                            domain=["Matching", "Not Matching"],
                            range=["#00B050", "#FF0000"]
                        ),
                        title=""
                    ),
                    tooltip=["Status", "Count"]
                )
                .properties(height=380, title=f"{pie_breakdown_col}: {selected_category}")
            )

            donut_labels = (
                alt.Chart(pie_summary_df)
                .mark_text(radius=120, size=10, color="#111111")
                .encode(
                    theta=alt.Theta("Count:Q"),
                    text=alt.Text("Count:Q", format=",")
                )
            )

            st.altair_chart(donut_chart + donut_labels, use_container_width=True)
