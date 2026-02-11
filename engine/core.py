import pandas as pd
import numpy as np
import numpy_financial as npf
from dataclasses import asdict
from .models import BuyParams, RentParams, EconomicParams

class FinancialEngine:
    def __init__(self, buy_params: BuyParams, rent_params: RentParams, econ_params: EconomicParams):
        self.buy = buy_params
        self.rent = rent_params
        self.econ = econ_params
        self.months = self.buy.mortgage_term_years * 12

    def calculate_mortgage_payment(self) -> float:
        """Calculates fixed monthly mortgage payment (P&I)."""
        loan_amount = self.buy.purchase_price * (1 - self.buy.down_payment_percent)
        if loan_amount <= 0:
            return 0.0
        monthly_rate = self.buy.mortgage_rate / 12
        payment = npf.pmt(monthly_rate, self.months, -loan_amount)
        return float(payment)

    def run_simulation(self) -> pd.DataFrame:
        """Runs the month-by-month simulation for both scenarios."""
        
        # --- Pre-calculate inputs ---
        loan_amount = self.buy.purchase_price * (1 - self.buy.down_payment_percent)
        down_payment = self.buy.purchase_price * self.buy.down_payment_percent
        initial_buy_closing_costs = self.buy.purchase_price * self.buy.buying_closing_costs_percent
        
        # Initial Cash Outlay for Buy Scenario
        initial_cash_needed = down_payment + initial_buy_closing_costs

        # Monthly rates
        monthly_appreciation = (1 + self.buy.home_appreciation_rate)**(1/12) - 1
        monthly_inflation = (1 + self.econ.inflation_rate)**(1/12) - 1
        monthly_rent_inflation = (1 + self.rent.rent_inflation_rate)**(1/12) - 1
        monthly_inv_return = (1 + self.econ.investment_return_rate)**(1/12) - 1
        
        # Initialize arrays for speed
        months = np.arange(1, self.months + 1)
        
        # --- BUY SCENARIO ---
        # 1. Mortgage Amortization
        monthly_rate = self.buy.mortgage_rate / 12
        
        # Principal and Interest using numpy_financial
        # ipmt = interest payment, ppmt = principal payment
        # Note: npf.ipmt/ppmt takes period 1..n
        interest_payments = npf.ipmt(monthly_rate, months, self.months, -loan_amount)
        principal_payments = npf.ppmt(monthly_rate, months, self.months, -loan_amount)
        mortgage_payment = self.calculate_mortgage_payment() # Fixed P&I
        
        # Remaining balance
        remaining_balance = loan_amount - np.cumsum(principal_payments)
        remaining_balance = np.maximum(remaining_balance, 0) # Avoid negative dust
        
        # 2. Home Value
        home_value = self.buy.purchase_price * (1 + monthly_appreciation)**months
        
        # 3. Ongoing Buy Costs
        # Property Tax (Annual rate applied to current value / 12)
        # Often assessments lag, but let's assume it tracks value for conservative estimate, 
        # or we could make it track inflation. Let's track Home Value as standard.
        prop_tax = (home_value * self.buy.property_tax_rate) / 12
        
        # Maintenance (Annual rate / 12)
        maintenance = (home_value * self.buy.maintenance_rate) / 12
        
        # HOA (Inflates with general inflation)
        hoa = self.buy.hoa_monthly * (1 + monthly_inflation)**(months-1)
        
        # Home Insurance (Inflates)
        home_ins = self.buy.home_insurance_monthly * (1 + monthly_inflation)**(months-1)
        
        # Total Monthly Buy Cost (Cash outflow excluding principal, BUT principal is forced savings, 
        # not really a cost in P&L terms, but IT IS a cash outflow. 
        # For "Cash Flow Difference", we need Total Cash Outflow.)
        total_monthly_buy_cashflow = mortgage_payment + prop_tax + maintenance + hoa + home_ins

        # --- RENT SCENARIO ---
        # 1. Rent Payment
        current_rent = self.rent.monthly_rent * (1 + monthly_rent_inflation)**(months-1)
        
        # 2. Renters Insurance
        rent_ins = self.rent.renters_insurance_monthly * (1 + monthly_inflation)**(months-1)
        
        total_monthly_rent_cashflow = current_rent + rent_ins
        
        # --- CASH FLOW DIFFERENCE & INVESTING ---
        cash_surplus = total_monthly_rent_cashflow - total_monthly_buy_cashflow
        
        # "Invest the Difference" Portfolio
        # Initial corpus is the cash NOT spent on buying (Down payment + Closing costs)
        portfolio_value = np.zeros(self.months)
        current_portfolio = initial_cash_needed
        
        for i in range(self.months):
            # Grow logic: (Prev Balance + Contribution) * (1 + r)? Or Balance * (1+r) + Contribution?
            # Standard: Start month balance grows, then add month-end contribution.
            
            # Apply growth to opening balance
            current_portfolio *= (1 + monthly_inv_return)
            
            # Add surplus (if Rent is cheaper, surplus is positive -> Add to Rent portfolio?)
            # Wait. Logic check.
            # We are comparing "Buying defined home" vs "Renting + Investing".
            # The "Rent + Invest" scenario starts with the `initial_cash_needed`.
            # THEN, every month:
            #   If Buy costs $3000 and Rent costs $2000 => Renter saves $1000 => Invests it.
            #   If Buy costs $2000 and Rent costs $3000 => Renter pays extra => Withdraws $1000.
            
            # So, we add (Buy_Cost - Rent_Cost) to the Renter's portfolio?
            #   Yes: If Buy=3000, Rent=2000. Difference = 1000. Renter has this extra cash.
            #   So Contribution = Total_Buy_Cashflow - Total_Rent_Cashflow.
            
            contribution = total_monthly_buy_cashflow[i] - total_monthly_rent_cashflow[i]
            current_portfolio += contribution
            
            portfolio_value[i] = current_portfolio

        # --- NET WORTH CALCULATION ---
        
        # Net Worth Buy = Home Value - Mortgage Balance - Selling Costs
        selling_costs = home_value * self.buy.selling_closing_costs_percent
        net_worth_buy = home_value - remaining_balance - selling_costs
        
        # Net Worth Rent = Portfolio Value
        net_worth_rent = portfolio_value

        # Create DataFrame
        data = {
            'Month': months,
            'Year': months / 12,
            
            # Buy Data
            'Home_Value': home_value,
            'Mortgage_Balance': remaining_balance,
            'Equity': home_value - remaining_balance, # Raw equity ignoring selling costs
            'Total_Buy_Cost': total_monthly_buy_cashflow,
            'Net_Worth_Buy': net_worth_buy,
            
            # Rent Data
            'Rent_Payment': current_rent,
            'Total_Rent_Cost': total_monthly_rent_cashflow,
            'Portfolio_Value': portfolio_value,
            'Net_Worth_Rent': net_worth_rent,
            
            # Comparison
            'Investable_Surplus': total_monthly_buy_cashflow - total_monthly_rent_cashflow
        }
        
        return pd.DataFrame(data)

    def get_summary(self, df: pd.DataFrame):
        """Returns key metrics from the final month."""
        final = df.iloc[-1]
        start = df.iloc[0]
        
        return {
            'initial_investment': self.buy.purchase_price * self.buy.down_payment_percent + self.buy.purchase_price * self.buy.buying_closing_costs_percent,
            'final_net_worth_buy': final['Net_Worth_Buy'],
            'final_net_worth_rent': final['Net_Worth_Rent'],
            'breakeven_year': self._find_breakeven(df),
            'years': self.buy.mortgage_term_years
        }

    def _find_breakeven(self, df: pd.DataFrame):
        """Finds the first year where Buy Net Worth exceeds Rent Net Worth."""
        # Check if it ever verifies
        mask = df['Net_Worth_Buy'] > df['Net_Worth_Rent']
        if not mask.any():
            return None # Rent always wins
        
        # If it starts winning immediately (unlikely with closing costs)
        if mask.all():
            return 0
            
        # Find first index where it crosses
        # We need to handle oscillation? Assuming monotonic trend usually.
        cross_idx = mask.idxmax()
        return df.iloc[cross_idx]['Year']
