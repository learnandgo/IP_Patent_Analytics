"""
Patent Analytics Demo - Real Data
All data and column names are UPPERCASE
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Patent Analytics Demo",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# LOAD DATA
# ============================================================

@st.cache_data
def load_patents():
    """Load patent data from CSV"""
    try:
        # Try UTF-8 first, if that fails try Latin-1
        try:
            df = pd.read_csv('data/sample_patents.csv', encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv('data/sample_patents.csv', encoding='latin-1')
        
        # Ensure all column names are uppercase
        df.columns = df.columns.str.upper()
        
        # Convert FILING DATE to datetime if it exists
        if 'FILING DATE' in df.columns:
            df['FILING DATE'] = pd.to_datetime(df['FILING DATE'], errors='coerce')
        
        return df
    except FileNotFoundError:
        st.error("❌ Error: Please create data/sample_patents.csv first")
        st.stop()

# Load data
df = load_patents()

# ============================================================
# SIDEBAR - FILTERS
# ============================================================

st.sidebar.title("🔍 Filters")
st.sidebar.markdown("---")

# Domain filter
if 'DOMAIN' in df.columns:
    domains = ["ALL"] + sorted(df['DOMAIN'].unique().tolist())
    selected_domain = st.sidebar.selectbox(
        "Select Domain",
        domains,
        help="Filter patents by technology domain"
    )
else:
    selected_domain = "ALL"

# Year filter (if FILING DATE exists)
if 'FILING DATE' in df.columns and pd.notna(df['FILING DATE']).any():
    min_year = int(df['FILING DATE'].dt.year.min())
    max_year = int(df['FILING DATE'].dt.year.max())
    year_range = st.sidebar.slider(
        "Filing Year Range",
        min_value=min_year,
        max_value=max_year,
        value=(min_year, max_year),
        help="Filter patents by filing year"
    )
else:
    year_range = (2000, 2030)

# Apply filters
filtered_df = df.copy()

if selected_domain != "ALL" and 'DOMAIN' in df.columns:
    filtered_df = filtered_df[filtered_df['DOMAIN'] == selected_domain]

if 'FILING DATE' in df.columns and pd.notna(df['FILING DATE']).any():
    filtered_df = filtered_df[
        (filtered_df['FILING DATE'].dt.year >= year_range[0]) &
        (filtered_df['FILING DATE'].dt.year <= year_range[1])
    ]

# Add info to sidebar
st.sidebar.markdown("---")
st.sidebar.info(
    f"📊 **Current View:**\n"
    f"- Domain: {selected_domain}\n"
    f"- Years: {year_range[0]}-{year_range[1]}\n"
    f"- Patents: {len(filtered_df)}"
)

# ============================================================
# HEADER
# ============================================================

st.title("⚡ Patent Analytics Demo")
st.markdown(
    "Real patent data across multiple technology domains"
)

# ============================================================
# ROW 1: KEY METRICS
# ============================================================

st.subheader("📈 Key Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Patents",
        len(filtered_df),
        help="Number of patents in current view"
    )

with col2:
    total_pages = filtered_df['PAGES'].sum() if 'PAGES' in filtered_df.columns else 0
    avg_pages = total_pages / len(filtered_df) if len(filtered_df) > 0 else 0
    st.metric(
        "Avg Pages per Patent",
        f"{avg_pages:.1f}",
        help="Average pages per patent"
    )

with col3:
    unique_applicants = filtered_df['APPLICANT NAME'].nunique() if 'APPLICANT NAME' in filtered_df.columns else 0
    st.metric(
        "Unique Applicants",
        unique_applicants,
        help="Number of different applicants"
    )

with col4:
    total_pages = filtered_df['PAGES'].sum() if 'PAGES' in filtered_df.columns else 0
    st.metric(
        "Total Pages",
        int(total_pages),
        help="Total pages in all patents"
    )

st.markdown("---")

# ============================================================
# ROW 2: FILING TRENDS
# ============================================================

if 'FILING DATE' in df.columns and pd.notna(df['FILING DATE']).any():
    st.subheader("📅 Filing Trends Over Time")
    
    trends = filtered_df[pd.notna(filtered_df['FILING DATE'])].groupby(
        filtered_df['FILING DATE'].dt.year
    ).size().reset_index(name='COUNT')
    
    if len(trends) > 0:
        # Create figure with integer x-axis (years)
        fig = px.line(
            data_frame=trends,
            x=trends.iloc[:, 0],
            y='COUNT',
            markers=True,
            title="Patent Filings by Year",
            labels={'0': 'Year', 'COUNT': 'Number of Patents'},
            line_shape='spline'
        )
        fig.update_xaxes(tickformat='d', tickmode='linear')
        fig.update_traces(marker=dict(size=8), line=dict(width=3))
        
        st.plotly_chart(fig, use_container_width=True, key="filing_trends")
    
    st.markdown("---")

# ============================================================
# ROW 3: DOMAIN-SPECIFIC INSIGHTS
# ============================================================

if 'DOMAIN' in df.columns:
    st.subheader("🔬 Domain-Specific Insights")
    
    # Create tabular view of all domains (using filtered data)
    domain_insights = []
    for domain in sorted(filtered_df['DOMAIN'].unique()):
        domain_data = filtered_df[filtered_df['DOMAIN'] == domain]
        top_applicant = domain_data['APPLICANT NAME'].mode()[0] if 'APPLICANT NAME' in domain_data.columns and len(domain_data) > 0 else "N/A"
        
        domain_insights.append({
            'DOMAIN': domain,
            'PATENTS': len(domain_data),
            'APPLICANTS': domain_data['APPLICANT NAME'].nunique() if 'APPLICANT NAME' in domain_data.columns else 0,
            'TOP APPLICANT': top_applicant
        })
    
    insights_df = pd.DataFrame(domain_insights)
    st.dataframe(insights_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")

# ============================================================
# ROW 4: APPLICANT ANALYSIS
# ============================================================

st.subheader("🏢 Applicant Analysis")

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Top 10 Applicants")
    if 'APPLICANT NAME' in filtered_df.columns:
        top_applicants = filtered_df['APPLICANT NAME'].value_counts().head(10)
        
        fig = px.bar(
            x=top_applicants.index,
            y=top_applicants.values,
            title="Top 10 Applicants",
            labels={'x': 'Applicant', 'y': 'Number of Patents'},
            color=top_applicants.values,
            color_continuous_scale='BLUES'
        )
        fig.update_xaxes(tickangle=45)
        
        st.plotly_chart(fig, use_container_width=True, key="top_applicants")

with col2:
    st.markdown("#### Patents by Pages (Distribution)")
    if 'PAGES' in filtered_df.columns:
        fig = px.box(
            data_frame=filtered_df,
            y='PAGES',
            title="Patent Pages Distribution",
            labels={'PAGES': 'Number of Pages'}
        )
        
        st.plotly_chart(fig, use_container_width=True, key="pages_distribution")

st.markdown("---")

# ============================================================
# ROW 5: ALL APPLICANTS SUMMARY
# ============================================================

st.subheader("📊 All Applicants Summary (Long Tail Distribution)")

if 'APPLICANT NAME' in filtered_df.columns:
    all_applicants = filtered_df['APPLICANT NAME'].value_counts().reset_index()
    all_applicants.columns = ['APPLICANT', 'PATENT COUNT']
    
    # Create long tail bar chart
    fig = px.bar(
        data_frame=all_applicants,
        x='APPLICANT',
        y='PATENT COUNT',
        title=f"All Applicants by Patent Count ({len(all_applicants)} applicants)",
        labels={'APPLICANT': 'Applicant', 'PATENT COUNT': 'Number of Patents'},
        color='PATENT COUNT',
        color_continuous_scale='BLUES'
    )
    fig.update_xaxes(tickangle=90)
    fig.update_layout(height=500)
    
    st.plotly_chart(fig, use_container_width=True, key="all_applicants")
    
    # Show table
    st.markdown("#### All Applicants Patent Counts")
    st.dataframe(all_applicants, use_container_width=True, hide_index=True)
    
    # Download option for all applicants
    csv = all_applicants.to_csv(index=False)
    st.download_button(
        label="📥 Download All Applicants Data",
        data=csv,
        file_name="all_applicants.csv",
        mime="text/csv"
    )

st.markdown("---")

# ============================================================
# ROW 6: COMPARATIVE ANALYSIS
# ============================================================

st.subheader("📊 Comparative Analysis")

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### Patents by Domain (Summary)")
    
    if 'DOMAIN' in filtered_df.columns:
        summary_data = []
        for domain in sorted(filtered_df['DOMAIN'].unique()):
            domain_data = filtered_df[filtered_df['DOMAIN'] == domain]
            summary_data.append({
                'DOMAIN': domain,
                'PATENTS': len(domain_data),
                'APPLICANTS': domain_data['APPLICANT NAME'].nunique() if 'APPLICANT NAME' in domain_data.columns else 0,
                'AVG PAGES': f"{domain_data['PAGES'].mean():.1f}" if 'PAGES' in domain_data.columns else "N/A"
            })
        
        summary_df = pd.DataFrame(summary_data)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

with col2:
    st.markdown("#### Pages by Domain")
    if 'PAGES' in filtered_df.columns and 'DOMAIN' in filtered_df.columns:
        fig = px.box(
            data_frame=filtered_df,
            y='PAGES',
            x='DOMAIN' if selected_domain == 'ALL' else None,
            title="Patent Pages by Domain",
            labels={'PAGES': 'Number of Pages', 'DOMAIN': 'Domain'}
        )
        
        st.plotly_chart(fig, use_container_width=True, key="pages_by_domain")

st.markdown("---")

# ============================================================
# ROW 7: PATENT DETAILS TABLE WITH USPTO LINKS & FILTERING
# ============================================================

st.subheader("📋 Patent Details & Download")

# Determine which columns to display (key columns)
display_cols = []
key_cols = ['SOURCE FILE', 'DOCUMENT ID', 'TITLE', 'APPLICANT NAME', 'FILING DATE', 
            'CPCI', 'CPCA', 'INVENTOR', 'PRIMARY EXAMINER', 'PAGES', 'RELEVANCY']
for col in key_cols:
    if col in filtered_df.columns:
        display_cols.append(col)

st.markdown("---")

if display_cols:
    display_df = filtered_df[display_cols].copy()
    
    # Format FILING DATE if it exists
    if 'FILING DATE' in display_df.columns:
        display_df['FILING DATE'] = pd.to_datetime(display_df['FILING DATE'], errors='coerce').dt.strftime('%Y-%m-%d')
    
    # Create USPTO link
    def create_uspto_link(patent_id):
        """Create clickable link to USPTO patent"""
        if pd.isna(patent_id) or patent_id == '':
            return patent_id
        # Clean patent ID (remove extra spaces)
        clean_id = str(patent_id).strip().replace(' ', '')
        return f'[{clean_id}](https://ppubs.uspto.gov/pubwebapp/static/pages/landing.html?search_text={clean_id})'
    
    # Add USPTO link column
    display_df['PATENT LINK'] = display_df['DOCUMENT ID'].apply(create_uspto_link)
    
    # Prepare columns to show
    show_cols = ['SOURCE FILE', 'PATENT LINK', 'TITLE', 'APPLICANT NAME', 'FILING DATE', 'CPCI', 'INVENTOR', 'PAGES']
    show_cols = [col for col in show_cols if col in display_df.columns or col == 'PATENT LINK']
    
    # Sort and display
    sorted_df = display_df.sort_values(by=display_cols[0], ascending=False) if len(display_cols) > 0 else display_df
    
    # ADD COLUMN FILTERING
    st.write("**Filter by columns below:**")
    col_filters = st.columns(min(3, len(show_cols)))
    
    filter_dict = {}
    for idx, col in enumerate(['SOURCE FILE', 'APPLICANT NAME', 'CPCI']):
        if idx < len(col_filters):
            with col_filters[idx]:
                if col in sorted_df.columns:
                    unique_vals = ["ALL"] + sorted(sorted_df[col].dropna().unique().tolist())
                    selected_val = st.selectbox(
                        f"Filter {col}",
                        unique_vals,
                        key=f"filter_{col}"
                    )
                    if selected_val != "ALL":
                        filter_dict[col] = selected_val
    
    # Apply column filters
    filtered_for_display = sorted_df.copy()
    for col, val in filter_dict.items():
        filtered_for_display = filtered_for_display[filtered_for_display[col] == val]
    
    # Display as dataframe
    st.dataframe(filtered_for_display[show_cols], use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # ============================================================
    # DOWNLOAD OPTIONS
    # ============================================================
    
    st.subheader("📥 Download Patent Data")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**Currently Filtered Results**")
        csv = filtered_for_display[display_cols].to_csv(index=False)
        st.download_button(
            label="📥 Download Filtered Patents",
            data=csv,
            file_name="filtered_patents.csv",
            mime="text/csv",
            key="download_filtered"
        )
    
    with col2:
        st.markdown("**All Patents (Current Domain/Year)**")
        csv_all = filtered_df[display_cols].to_csv(index=False)
        st.download_button(
            label="📥 Download All Patents",
            data=csv_all,
            file_name="all_patents.csv",
            mime="text/csv",
            key="download_all"
        )
    
    with col3:
        st.markdown("**Full Dataset**")
        csv_full = df[display_cols].to_csv(index=False)
        st.download_button(
            label="📥 Download Full Dataset",
            data=csv_full,
            file_name="complete_dataset.csv",
            mime="text/csv",
            key="download_full"
        )
    
    # Information about Patent Status fields
    st.info(
        "📌 **Download Options:**\n"
        "- **Filtered Patents**: Shows results based on your column filters above\n"
        "- **All Patents**: Shows all patents in current domain/year view\n"
        "- **Full Dataset**: Shows all 2,333 patents with all columns\n\n"
        "📌 **Patent Status Info:** The USPTO database includes patent status fields such as:"
        " FILED, GRANTED, EXPIRED, REISSUE, CONTINUATION, etc. "
        "To view detailed patent status information, click on any Patent Link above to visit "
        "the official USPTO patent page where you can see the complete prosecution history and status."
    )
else:
    st.write("No data to display")

st.markdown("---")
