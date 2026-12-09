import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import re

# إعدادات الصفحة لتكون متجاوبة ومناسبة للموبايل والكمبيوتر
st.set_page_config(page_title="المستشار الذكي لتحليل البيانات", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 2rem;}
    div[data-testid="stMetricValue"] {font-size: 1.4rem;}
</style>
""", unsafe_allow_html=True)

st.title("📊 منصة التحليل الاستشاري الشاملة")
st.caption("منهجية استشارية آلية: تنظيف محصن • استكشاف بصري • كشف تسرب الأرباح • محاكاة مالية")

# دالة ذكية للتعرف التلقائي على أي عمود في أي ملف
def auto_detect_column(columns, keywords, fallback_idx=0):
    for kw in keywords:
        for col in columns:
            if kw in col.lower():
                return col
    return columns[min(fallback_idx, len(columns)-1)]

# دالة لتوليد أزرار تحميل الصور بجودة عالية متوافقة مع الموبايل
def render_chart_with_download(fig, filename, key_id):
    fig.update_layout(margin=dict(l=15, r=15, t=45, b=15), template="plotly_white")
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    try:
        img_bytes = fig.to_image(format="png", width=1000, height=550, scale=2)
        st.download_button(
            label=f"📸 حفظ المخطط كصورة ({filename})",
            data=img_bytes,
            file_name=f"{filename}.png",
            mime="image/png",
            key=key_id,
            use_container_width=True
        )
    except Exception:
        st.caption("💡 لتفعيل الحفظ المباشر للصور، تأكد من وجود مكتبة kaleido في ملف المتطلبات.")

# 1. رفع الملف
uploaded_file = st.file_uploader("📂 ارفع ملف البيانات (CSV أو Excel) للبدء فوراً", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    try:
        df_raw = pd.read_csv(uploaded_file) if uploaded_file.name.endswith('.csv') else pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"حدث خطأ أثناء قراءة الملف: {e}")
        st.stop()

    cols = df_raw.columns.tolist()

    # التعرف التلقائي الذكي على الأعمدة مع إمكانية التعديل اليدوي من القائمة الجانبية
    auto_date = auto_detect_column(cols, ['date', 'time', 'تاريخ', 'يوم', 'شهر'], 0)
    auto_sales = auto_detect_column(cols, ['sale', 'rev', 'amount', 'price', 'total', 'مبيعات', 'ايراد', 'إيراد', 'مبلغ'], 1)
    auto_profit = auto_detect_column(cols, ['profit', 'net', 'margin', 'gain', 'ربح', 'ارباح', 'أرباح', 'صافي'], 2)
    auto_cat = auto_detect_column(cols, ['cat', 'prod', 'item', 'type', 'segment', 'فئة', 'قسم', 'منتج', 'نوع'], 3)
    auto_cust = auto_detect_column(cols, ['cust', 'client', 'user', 'id', 'عميل', 'زبون', 'مستخدم'], -1)
    auto_disc = auto_detect_column(cols, ['disc', 'promo', 'off', 'خصم', 'تخفيض'], -1)

    with st.sidebar:
        st.header("⚙️ الضبط الذكي للأعمدة")
        st.caption("تم التعرف على الأعمدة تلقائياً، يمكنك تغييرها عند الحاجة:")
        date_col = st.selectbox("عمود التاريخ:", cols, index=cols.index(auto_date))
        sales_col = st.selectbox("عمود المبيعات/الإيرادات:", cols, index=cols.index(auto_sales))
        profit_col = st.selectbox("عمود الأرباح:", cols, index=cols.index(auto_profit))
        cat_col = st.selectbox("عمود الفئة/المنتج:", cols, index=cols.index(auto_cat))
        
        cust_options = ["غير متوفر"] + cols
        cust_default = cust_options.index(auto_cust) if auto_cust in cols and any(k in auto_cust.lower() for k in ['cust', 'client', 'user', 'عميل']) else 0
        cust_col = st.selectbox("عمود العميل (لـ RFM والأفواج):", cust_options, index=cust_default)
        
        disc_options = ["غير متوفر"] + cols
        disc_default = disc_options.index(auto_disc) if auto_disc in cols and any(k in auto_disc.lower() for k in ['disc', 'خصم']) else 0
        disc_col = st.selectbox("عمود الخصم:", disc_options, index=disc_default)

    # 2. الفحص والتنظيف المحصّن (Data Cleaning & Guard)
    def clean_numeric_series(series):
        cleaned = series.astype(str).apply(lambda x: re.sub(r'[^\d.-]', '', x))
        return pd.to_numeric(cleaned, errors='coerce').fillna(0.0)

    df = df_raw.copy()
    initial_rows = len(df)
    
    # حذف التكرارات
    df.drop_duplicates(inplace=True)
    dups_removed = initial_rows - len(df)

    # تنظيف الأرقام والعملات
    df[sales_col] = clean_numeric_series(df[sales_col])
    df[profit_col] = clean_numeric_series(df[profit_col])
    if disc_col != "غير متوفر":
        df[disc_col] = clean_numeric_series(df[disc_col])
        # توحيد النسب المئوية (إذا كانت مكتوبة كـ 20 بدلاً من 0.20)
        if df[disc_col].max() > 1:
            df[disc_col] = df[disc_col] / 100.0

    # معالجة التواريخ واستبعاد التالفة
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
    bad_dates = df[date_col].isna().sum()
    df.dropna(subset=[date_col], inplace=True)

    # كشف القيم الشاذة بمعادلة IQR
    Q1, Q3 = df[sales_col].quantile(0.25), df[sales_col].quantile(0.75)
    IQR = Q3 - Q1
    lower_bound, upper_bound = Q1 - 1.5 * IQR, Q3 + 1.5 * IQR
    outliers_df = df[(df[sales_col] < lower_bound) | (df[sales_col] > upper_bound)]
    outliers_count = len(outliers_df)

    # الفلاتر التفاعلية (في الواجهة الرئيسية لسهولة الاستخدام من الموبايل)
    with st.expander("🔍 الفلاتر التفاعلية وخيارات التنظيف (اضغط للفتح)", expanded=False):
        exclude_outliers = st.checkbox("عزل القيم الشاذة (Outliers) لمنع تشويه المتوسطات", value=False)
        all_cats = df[cat_col].astype(str).unique().tolist()
        selected_cats = st.multiselect("تصفية حسب الفئة:", all_cats, default=all_cats)
        min_d, max_d = df[date_col].min().date(), df[date_col].max().date()
        date_range = st.date_input("النطاق الزمني:", [min_d, max_d])

    # تطبيق الفلاتر
    df_clean = df.copy()
    if exclude_outliers:
        df_clean = df_clean[(df_clean[sales_col] >= lower_bound) & (df_clean[sales_col] <= upper_bound)]
    
    if len(date_range) == 2:
        df_clean = df_clean[(df_clean[date_col].dt.date >= date_range[0]) & (df_clean[date_col].dt.date <= date_range[1])]
    
    df_clean = df_clean[df_clean[cat_col].astype(str).isin(selected_cats)]

    if df_clean.empty:
        st.warning("لا توجد بيانات تطابق الفلاتر المختارة. يرجى توسيع نطاق الفلاتر.")
        st.stop()

    # ملخص التنظيف المحصن
    with st.expander("🛡️ تقرير الفحص والتنظيف المحصّن (Data Guard)"):
        g1, g2, g3, g4 = st.columns(4)
        g1.metric("تكرارات محذوفة", dups_removed)
        g2.metric("تواريخ تالفة مستبعدة", bad_dates)
        g3.metric("قيم شاذة (IQR)", outliers_count)
        g4.metric("سجلات صالحة", len(df_clean))

    # كروت مؤشرات الأداء الرئيسية (KPIs)
    st.subheader("📌 مؤشرات الأداء الرئيسية (KPIs)")
    tot_sales = df_clean[sales_col].sum()
    tot_profit = df_clean[profit_col].sum()
    margin = (tot_profit / tot_sales * 100) if tot_sales != 0 else 0
    avg_order = df_clean[sales_col].mean()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي المبيعات", f"{tot_sales:,.0f}")
    k2.metric("صافي الربح", f"{tot_profit:,.0f}")
    k3.metric("هامش الربح", f"{margin:.1f}%")
    k4.metric("متوسط قيمة الطلب", f"{avg_order:,.0f}")

    # 3. الاستكشاف البصري الأساسي (EDA)
    st.subheader("📈 الاستكشاف البصري الأساسي (EDA)")
    tab1, tab2, tab3 = st.tabs(["الاتجاه الزمني", "قاعدة باريتو 80/20", "مصفوفة الفرص والأداء"])

    with tab1:
        df_trend = df_clean.set_index(date_col).resample('ME')[[sales_col, profit_col]].sum().reset_index()
        fig_trend = px.line(df_trend, x=date_col, y=[sales_col, profit_col], markers=True,
                            title="تطور المبيعات والأرباح شهرياً",
                            labels={"value": "القيمة", date_col: "الشهر", "variable": "المؤشر"})
        render_chart_with_download(fig_trend, "1_Monthly_Trend", "btn_trend")

    with tab2:
        pareto = df_clean.groupby(cat_col)[sales_col].sum().sort_values(ascending=False).reset_index()
        pareto['النسبة_التراكمية'] = (pareto[sales_col].cumsum() / pareto[sales_col].sum() * 100) if pareto[sales_col].sum() != 0 else 0
        fig_pareto = go.Figure()
        fig_pareto.add_trace(go.Bar(x=pareto[cat_col], y=pareto[sales_col], name="المبيعات", marker_color="#2E86C1"))
        fig_pareto.add_trace(go.Scatter(x=pareto[cat_col], y=pareto['النسبة_التراكمية'], name="النسبة التراكمية %", yaxis="y2", mode="lines+markers", marker_color="#E74C3C"))
        fig_pareto.update_layout(
            title="تحليل باريتو (80/20) لتحديد الفئات الذهبية",
            yaxis=dict(title="المبيعات"),
            yaxis2=dict(title="النسبة التراكمية %", overlaying="y", side="right", range=[0, 105])
        )
        render_chart_with_download(fig_pareto, "2_Pareto_80_20", "btn_pareto")

    with tab3:
        matrix = df_clean.groupby(cat_col).agg({sales_col: 'sum', profit_col: 'sum'}).reset_index()
        matrix['هامش_الربح_%'] = np.where(matrix[sales_col] != 0, (matrix[profit_col] / matrix[sales_col]) * 100, 0)
        fig_matrix = px.scatter(matrix, x=sales_col, y='هامش_الربح_%', size=matrix[sales_col].abs(), color=cat_col, text=cat_col,
                                title="مصفوفة الفرص والأداء (حجم المبيعات مقابل هامش الربح)")
        fig_matrix.add_hline(y=matrix['هامش_الربح_%'].mean(), line_dash="dash", line_color="gray")
        fig_matrix.add_vline(x=matrix[sales_col].mean(), line_dash="dash", line_color="gray")
        render_chart_with_download(fig_matrix, "3_Opportunity_Matrix", "btn_matrix")

    # 4. التحليل الاستشاري العميق (Deep-Dive Diagnostics)
    st.subheader("🔬 التحليل الاستشاري العميق")
    d_tab1, d_tab2, d_tab3 = st.tabs(["تسرب الأرباح ومفارقة سيمبسون", "تقسيم العملاء (RFM)", "تحليل الأفواج (Cohort)"])

    with d_tab1:
        loss_df = df_clean[df_clean[profit_col] < 0]
        total_loss = abs(loss_df[profit_col].sum())
        st.error(f"🚨 **كشف تسرب الأرباح:** تم رصد **{len(loss_df)}** معاملة خاسرة تستنزف **{total_loss:,.0f}** من أرباح الشركة.")
        
        # تفكيك المتوسطات لتجنب مفارقة سيمبسون
