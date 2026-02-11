import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from engine.models import BuyParams, RentParams, EconomicParams
from engine.core import FinancialEngine

def load_css():
    css_path = os.path.join(os.path.dirname(__file__), "styles.css")
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def main():
    st.set_page_config(page_title="Buy vs. Rent Calculator", layout="wide")
    load_css()

    st.title("Buy vs. Rent: The Definitive Model")
    st.markdown("Compare the long-term financial outcome of buying a home versus renting and investing the difference.")

    # --- Sidebar Inputs ---
    st.sidebar.header("Scenario Inputs (INR)")
    
    with st.sidebar.expander("Global & Economic", expanded=True):
        inflation_rate = st.number_input("Inflation Rate (%)", value=6.0, step=0.1) / 100
        investment_return = st.number_input("Investment Return (%)", value=12.0, step=0.1, help="Expected annual return on SIPs/Equity") / 100

    with st.sidebar.expander("Buy Scenario", expanded=True):
        purchase_price = st.number_input("Purchase Price (₹)", value=7500000, step=100000, format="%d")
        down_payment_pct = st.number_input("Down Payment (%)", value=20.0, step=1.0) / 100
        mortgage_rate = st.number_input("Home Loan Rate (%)", value=8.5, step=0.1) / 100
        term_years = st.number_input("Loan Tenure (Years)", value=20, step=5)
        
        home_appreciation = st.number_input("Home Appreciation (%)", value=5.0, step=0.1) / 100
        prop_tax_rate = st.number_input("Property Tax Rate (%)", value=0.2, step=0.1, help="Annual tax as % of value") / 100
        maintenance_rate = st.number_input("Maintenance Rate (%)", value=0.5, step=0.1) / 100
        hoa = st.number_input("Monthly Maintenance (HOA) (₹)", value=3000, step=500)
        home_ins = st.number_input("Monthly Home Insurance (₹)", value=500, step=100)
        
        buy_closing_costs = st.number_input("Buying Closing Costs (%)", value=6.0, step=0.5, help="Stamp Duty & Registration") / 100
        sell_closing_costs = st.number_input("Selling Closing Costs (%)", value=1.0, step=0.5, help="Brokerage") / 100

    with st.sidebar.expander("Rent Scenario", expanded=True):
        monthly_rent = st.number_input("Monthly Rent (₹)", value=20000, step=1000)
        rent_inflation = st.number_input("Rent Inflation (%)", value=5.0, step=0.1) / 100
        rent_ins = st.number_input("Renters Insurance (₹)", value=0, step=100)

    # --- Calculation ---
    buy_params = BuyParams(
        purchase_price=purchase_price,
        down_payment_percent=down_payment_pct,
        mortgage_rate=mortgage_rate,
        mortgage_term_years=term_years,
        property_tax_rate=prop_tax_rate,
        maintenance_rate=maintenance_rate,
        home_appreciation_rate=home_appreciation,
        buying_closing_costs_percent=buy_closing_costs,
        selling_closing_costs_percent=sell_closing_costs,
        hoa_monthly=hoa,
        home_insurance_monthly=home_ins
    )
    
    rent_params = RentParams(
        monthly_rent=monthly_rent,
        rent_inflation_rate=rent_inflation,
        renters_insurance_monthly=rent_ins
    )
    
    econ_params = EconomicParams(
        inflation_rate=inflation_rate,
        investment_return_rate=investment_return
    )

    engine = FinancialEngine(buy_params, rent_params, econ_params)
    df = engine.run_simulation()
    summary = engine.get_summary(df)

    # --- Dashboard ---
    
    # KPIs
    final_buy_nw = summary['final_net_worth_buy']
    final_rent_nw = summary['final_net_worth_rent']
    diff = final_buy_nw - final_rent_nw
    winner = "Buy" if diff > 0 else "Rent"
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Final Net Worth (Buy)", f"₹{final_buy_nw:,.0f}", delta=None)
    col2.metric("Final Net Worth (Rent)", f"₹{final_rent_nw:,.0f}", delta=None)
    col3.metric("Difference", f"₹{abs(diff):,.0f}", delta=f"{winner} wins", delta_color="normal")

    if summary['breakeven_year']:
        st.info(f"**Breakeven Point**: Buying becomes more profitable than renting after **{summary['breakeven_year']:.1f} years**.")
    else:
        if winner == "Start": # Should not happen unless logic
             pass
        elif winner == "Buy":
             st.info("Buying is mathematically better from year 0 (unlikely, check closing costs).")
        else:
             st.warning("Renting is financially better for the entire period.")

    # --- Charts ---
    st.markdown("---")
    st.subheader("Financial Trajectory")

    # 1. Net Worth Comparison (Line Chart)
    fig_nw = go.Figure()
    fig_nw.add_trace(go.Scatter(
        x=df['Year'], y=df['Net_Worth_Buy'], 
        mode='lines', name='Buy Net Worth', 
        line=dict(color='#2563eb', width=3)
    ))
    fig_nw.add_trace(go.Scatter(
        x=df['Year'], y=df['Net_Worth_Rent'], 
        mode='lines', name='Rent Net Worth', 
        line=dict(color='#dc2626', width=3)
    ))
    fig_nw.update_layout(
        title="Net Worth Over Time",
        xaxis_title="Years",
        yaxis_title="Net Worth (₹)",
        hovermode="x unified",
        legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
        template="plotly_white"
    )
    st.plotly_chart(fig_nw, use_container_width=True)

    col_charts_1, col_charts_2 = st.columns(2)
    
    with col_charts_1:
        # 2. Wealth Composition (Area Chart for Buyer)
        st.write("#### Buyer's Equity vs Debt")
        fig_equity = go.Figure()
        fig_equity.add_trace(go.Scatter(
            x=df['Year'], y=df['Home_Value'], 
            name='Home Value',
            fill='tozeroy',
            line=dict(color='#10b981')
        ))
        fig_equity.add_trace(go.Scatter(
            x=df['Year'], y=df['Mortgage_Balance'], 
            name='Mortgage Debt',
            fill='tozeroy',
            line=dict(color='#ef4444')
        ))
        fig_equity.update_layout(
            title="Home Equity Build-up",
            xaxis_title="Years",
            yaxis_title="Value (₹)",
            hovermode="x unified",
            template="plotly_white"
        )
        st.plotly_chart(fig_equity, use_container_width=True)

    with col_charts_2:
        # 3. Accumulated Costs (Cumulative) - Optional, or Portfolio Growth
        st.write("#### Renter's Investment Portfolio")
        fig_port = go.Figure()
        fig_port.add_trace(go.Scatter(
            x=df['Year'], y=df['Portfolio_Value'],
            name='Investment Portfolio',
            fill='tozeroy',
            line=dict(color='#f59e0b')
        ))
        fig_port.update_layout(
            title="Investment Portfolio Growth",
            xaxis_title="Years",
            yaxis_title="Value (₹)",
            template="plotly_white"
        )
        st.plotly_chart(fig_port, use_container_width=True)

    # 4. Monthly Cash Flow Difference
    st.subheader("Cash Flow Analysis")
    fig_cf = go.Figure()
    fig_cf.add_trace(go.Bar(
        x=df['Year'], y=df['Investable_Surplus'],
        name='Investable Surplus (Rent Savings)',
        marker_color=df['Investable_Surplus'].apply(lambda x: '#10b981' if x >= 0 else '#ef4444')
    ))
    fig_cf.update_layout(
        title="Monthly Cash Flow Surplus (Rent vs Buy)",
        xaxis_title="Years",
        yaxis_title="Surplus (₹)",
        template="plotly_white"
    )
    st.plotly_chart(fig_cf, use_container_width=True)
    st.caption("Positive values mean Renting is cheaper (Savings invested). Negative means Buying is cheaper (Renter withdraws).")
    
    # Detailed Data
    with st.expander("View Detailed Year-by-Year Data"):
        display_df = df[['Year', 'Home_Value', 'Mortgage_Balance', 'Net_Worth_Buy', 'Portfolio_Value', 'Net_Worth_Rent']].copy()
        # Downsample to annual for table if too long? No, 360 rows is fine.
        # Maybe group by year?
        annual_df = display_df.groupby(display_df['Year'].apply(np.ceil)).last()
        st.dataframe(annual_df.style.format("{:,.0f}"))

if __name__ == "__main__":
    main()
