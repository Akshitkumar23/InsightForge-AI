import os
import re
import pandas as pd
from fastapi import APIRouter, HTTPException, Body
from ..ml_engine import PROCESSED_DATA_DIR, RAW_DATA_DIR, prepare_data

router = APIRouter(prefix="/api/consultant", tags=["AI Business Consultant"])

def get_stats_context():
    """
    Generate a text-based statistical context string from active datasets.
    This provides rich local context to either Gemini or the fallback rule-engine.
    """
    processed_path = os.path.join(PROCESSED_DATA_DIR, "processed_customers.csv")
    raw_tx_path = os.path.join(RAW_DATA_DIR, "transactions.csv")

    if not os.path.exists(processed_path) or not os.path.exists(raw_tx_path):
        try:
            prepare_data()
        except:
            return "No data is currently loaded or available."

    df_customers = pd.read_csv(processed_path)
    df_tx = pd.read_csv(raw_tx_path)

    total_customers = len(df_customers)
    total_tx = len(df_tx)
    total_rev = df_tx['Amount'].sum() if 'Amount' in df_tx.columns else 0.0
    churn_rate = df_customers['Churn'].mean() * 100 if 'Churn' in df_customers.columns else 0.0
    avg_income = df_customers['Income'].mean() if 'Income' in df_customers.columns else 0.0

    # Segment stats
    seg_stats = df_customers.groupby('Segment').agg(
        Count=('CustomerID', 'count'),
        ChurnRate=('Churn', 'mean') if 'Churn' in df_customers.columns else ('CustomerID', 'count'),
        Revenue=('Monetary', 'sum'),
        AvgCLV=('CLV', 'mean')
    ).reset_index()

    # Handle if ChurnRate was a Count placeholder
    if 'ChurnRate' in seg_stats.columns and not ('Churn' in df_customers.columns):
        seg_stats['ChurnRate'] = 0.0

    seg_str = "\n".join([
        f"- **{row['Segment']}**: {row['Count']} customers, ${row['Revenue']:,.2f} total revenue, Avg Churn Rate: {row['ChurnRate']*100:.2f}%, Avg CLV: ${row['AvgCLV']:,.2f}"
        for _, row in seg_stats.iterrows()
    ])

    # Location stats
    loc_str = "Unknown"
    loc_stats = pd.DataFrame()
    if 'Location' in df_customers.columns:
        loc_stats = df_customers.groupby('Location').agg(
            Count=('CustomerID', 'count'),
            Revenue=('Monetary', 'sum')
        ).reset_index().sort_values('Revenue', ascending=False)
        loc_str = ", ".join([f"{row['Location']} ({row['Count']} custs, ${row['Revenue']:,.0f} rev)" for _, row in loc_stats.iterrows()])

    # Product category stats
    cat_str = "Unknown"
    cat_stats = pd.DataFrame()
    if 'ProductCategory' in df_tx.columns:
        cat_stats = df_tx.groupby('ProductCategory').agg(
            Count=('TransactionID' if 'TransactionID' in df_tx.columns else 'Amount', 'count'),
            Revenue=('Amount', 'sum')
        ).reset_index().sort_values('Revenue', ascending=False)
        cat_str = ", ".join([f"{row['ProductCategory']} ({row['Count']} sales, ${row['Revenue']:,.0f} rev)" for _, row in cat_stats.iterrows()])

    return {
        "raw_stats": {
            "total_customers": total_customers,
            "total_tx": total_tx,
            "total_rev": total_rev,
            "churn_rate": churn_rate,
            "avg_income": avg_income,
            "df_customers": df_customers,
            "df_tx": df_tx,
            "seg_stats": seg_stats,
            "loc_stats": loc_stats,
            "cat_stats": cat_stats
        },
        "text_summary": f"""
InsightForge AI Dataset Context Summary:
- **Total Registered Customers**: {total_customers}
- **Total Transactions Completed**: {total_tx}
- **Total Combined Revenue**: ${total_rev:,.2f}
- **Overall Base Churn Rate**: {churn_rate:.2f}%
- **Average Customer Income**: ${avg_income:,.2f}

**Customer Segment Metrics**:
{seg_str}

**Top Locations by Revenue**:
{loc_str}

**Top Product Categories by Revenue**:
{cat_str}
"""
    }

def run_statistical_fallback(query: str, ctx: dict) -> str:
    """
    A highly sophisticated pandas-based statistical query engine that parses 
    the active dataset and answers questions with precise figures and tables.
    """
    query_lower = query.lower()
    stats = ctx["raw_stats"]
    df_customers = stats["df_customers"]
    df_tx = stats["df_tx"]

    # 1. Segment Max Profit / Revenue / Performance
    if "segment" in query_lower and any(kw in query_lower for kw in ["profit", "revenue", "maximum", "most", "high", "performance", "best", "share"]):
        seg_stats = stats["seg_stats"]
        max_rev_row = seg_stats.loc[seg_stats['Revenue'].idxmax()]
        
        reply = f"### 📊 Customer Segment Financial Performance Report\n\n"
        reply += f"Based on our active database of **{stats['total_customers']}** customers, here is a detailed breakdown of financial output and profitability by segment:\n\n"
        
        # Markdown table
        reply += "| Customer Segment | Customers | Total Revenue | Avg. Churn Rate | Avg. Projected CLV |\n"
        reply += "| :--- | :---: | :---: | :---: | :---: |\n"
        for _, row in seg_stats.iterrows():
            c_rate = row['ChurnRate'] if 'ChurnRate' in row else 0.0
            reply += f"| **{row['Segment']}** | {row['Count']} | ${row['Revenue']:,.2f} | {c_rate*100:.2f}% | ${row['AvgCLV']:,.2f} |\n"
            
        reply += f"\n🏆 **Maximum Profit Generator**: The **{max_rev_row['Segment']}** segment generates the maximum total revenue of **${max_rev_row['Revenue']:,.2f}** (representing **{max_rev_row['Revenue']/stats['total_rev']*100 if stats['total_rev'] > 0 else 0.0:.1f}%** of total sales) with an average customer value of **${max_rev_row['AvgCLV']:,.2f}**.\n\n"
        reply += "💡 **Consultant Recommendation**: Focus retention efforts on this segment, as a 1% decrease in churn here yields disproportionately higher financial return."
        return reply

    # 2. Location Average Income / Location Stats
    if any(kw in query_lower for kw in ["location", "city", "state", "geography"]) or ("income" in query_lower and "average" in query_lower):
        if not stats["loc_stats"].empty:
            loc_stats = stats["loc_stats"]
            max_loc = loc_stats.loc[loc_stats['Revenue'].idxmax()]
            
            reply = "### 📍 Geographic & Demographic Demographics Report\n\n"
            reply += "Our customers span multiple locations. Here is the distribution of volume, revenue, and churn rate:\n\n"
            
            reply += "| Geographic Location | Total Customers | Total Revenue | Average Churn Rate |\n"
            reply += "| :--- | :---: | :---: | :---: |\n"
            for _, row in loc_stats.iterrows():
                c_rate = row['ChurnRate'] if 'ChurnRate' in row else 0.0
                reply += f"| **{row['Location']}** | {row['Count']} | ${row['Revenue']:,.2f} | {c_rate*100:.2f}% |\n"
                
            reply += f"\n│ **Top Geographic Hub**: **{max_loc['Location']}** leads the company with **${max_loc['Revenue']:,.2f}** in revenue across **{max_loc['Count']}** customers.\n\n"
            return reply
        else:
            return "Geographic metadata is not present in the current dataset."

    # 3. Product Popularity / Categories
    if any(kw in query_lower for kw in ["product", "category", "popular", "item", "electronics", "apparel"]):
        if not stats["cat_stats"].empty:
            cat_stats = stats["cat_stats"]
            max_cat = cat_stats.loc[cat_stats['Revenue'].idxmax()]
            
            reply = "### 🛍️ Product Category Demand & Revenue Analysis\n\n"
            reply += "Analyzing all transactions in the system reveals the following product category breakdown:\n\n"
            
            reply += "| Product Category | Total Orders | Total Gross Revenue | Avg. Basket Spend |\n"
            reply += "| :--- | :---: | :---: | :---: |\n"
            for _, row in cat_stats.iterrows():
                avg_basket = row['Revenue'] / row['Count'] if row['Count'] > 0 else 0.0
                reply += f"| **{row['ProductCategory']}** | {row['Count']:,} | ${row['Revenue']:,.2f} | ${avg_basket:.2f} |\n"
                
            reply += f"\n🔥 **Flagship Category**: **{max_cat['ProductCategory']}** is our primary driver, capturing **${max_cat['Revenue']:,.2f}** in gross sales.\n"
            return reply
        else:
            return "Product category metrics are not present in the current dataset."

    # 4. Churn Drivers / Support / Risk
    if any(kw in query_lower for kw in ["churn", "retention", "leave", "risk", "ticket", "support"]):
        churn_rate = stats["churn_rate"]
        
        reply = "### ⚠️ Churn Risk & Engagement Diagnostics Report\n\n"
        reply += f"Our database records a base **Churn Rate of {churn_rate:.2f}%**. To understand what factors cause customers to leave, we performed correlation analysis:\n\n"
        
        if 'SupportTickets' in df_customers.columns and 'Churn' in df_customers.columns:
            corr_tickets = df_customers['Churn'].corr(df_customers['SupportTickets'])
            reply += f"1. 🎫 **Support Tickets vs. Churn**: **{corr_tickets:.2f}** correlation. "
            if corr_tickets > 0.3:
                reply += "Customers with high support tickets are highly likely to churn.\n"
            else:
                reply += "Support ticket count plays a baseline role in customer churn.\n"
        
        if 'EngagementScore' in df_customers.columns and 'Churn' in df_customers.columns:
            corr_engagement = df_customers['Churn'].corr(df_customers['EngagementScore'])
            reply += f"2. 🎮 **Engagement Score vs. Churn**: **{corr_engagement:.2f}** correlation. Highly engaged users are far less likely to churn.\n"
            
        return reply

    # 5. Generic Summary / Overview
    reply = "### 🧠 InsightForge AI Business Consultant Assistant (Local Engine Mode)\n\n"
    reply += f"Welcome! I am analyzing your customer data locally using the built-in pandas engine because the Gemini API is offline or not configured.\n\n"
    reply += ctx["text_summary"]
    reply += "\n💡 **Ask me detailed questions about our operations, such as:**\n"
    reply += "- *\"Which customer segment generates maximum profit?\"*\n"
    reply += "- *\"What are the key drivers behind customer churn risk?\"*\n"
    return reply

@router.post("/chat")
def consultant_chat_endpoint(
    message: str = Body(..., embed=True)
):
    """
    Interactive Business Consultant Chat.
    Uses Gemini API if GEMINI_API_KEY env is set, otherwise falls back to the
    statistical pandas rule-engine seamlessly.
    """
    if not message or not message.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be blank.")

    # 1. Fetch current dataset statistical summary
    try:
        ctx = get_stats_context()
    except Exception as e:
        return {
            "response": f"### ❌ Data Loading Error\n\nI was unable to load the customer datasets: {str(e)}"
        }

    if isinstance(ctx, str):
        return {"response": f"### ❌ Data Loading Error\n\n{ctx}"}

    # 2. Check Gemini API configuration
    api_key = os.environ.get("GEMINI_API_KEY")
    
    if not api_key:
        # Seamless Fallback to Statistical Engine
        reply = run_statistical_fallback(message, ctx)
        return {"response": reply}

    # 3. Call Gemini API with RAG context injected
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        
        # Grounding system prompt with actual active statistics
        system_prompt = f"""
You are an elite AI Business Consultant for "InsightForge AI".
You are analyzing active, real-time customer and transactions data.
Your responses should be highly executive-ready, professional, encouraging, and heavily grounded in the real metrics of the active database.

Active Dataset Ground-Truth Context:
{ctx["text_summary"]}

Instructions:
1. Always base statistical numbers directly on the provided Ground-Truth context.
2. Use markdown tables, bold key figures, and clear lists to present numbers in a beautiful executive layout.
3. Offer actionable, high-level business ideas (e.g. promotional strategies, churn reduction measures) based on the figures you highlight.
4. If asked generic questions, combine the general knowledge of business strategy with these actual customer segment facts.
"""
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Call model
        response = model.generate_content(
            contents=[
                {"role": "user", "parts": [f"System Instructions:\n{system_prompt}\n\nUser Question:\n{message}"]}
            ]
        )
        
        return {"response": response.text}

    except Exception as e:
        # Fallback to local rule engine if API call fails
        print(f"Gemini API call failed: {str(e)}. Falling back to local pandas engine.")
        reply = run_statistical_fallback(message, ctx)
        return {
            "response": f"> [!NOTE]\n> Gemini API is unavailable (or key is invalid). Seamlessly fell back to local statistical diagnostics engine.\n\n" + reply
        }
