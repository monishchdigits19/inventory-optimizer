# Inventory Analytics & Reorder Optimizer — Polished Edition

Streamlit app that analyzes your inventory, performs ABC classification by revenue, and suggests smart reorder quantities — with an attractive UI and simple controls.

## 🚀 Features

- **Upload CSV** or use included sample data
- **KPI cards**: total items, stock, sales, revenue
- **ABC Analysis**: interactive bar chart (A/B/C)
- **Category pie**: stock distribution
- **Reorder suggestions** with reorder point and suggested order quantity
- **Download CSV** of recommendations
- **Expander sections** to keep the UI neat

## 🧱 Data Schema

Your CSV should include these columns:

```csv
item_id,item_name,category,current_stock,monthly_sales,unit_cost,lead_time_days,safety_stock
```

- **reorder_point** = demand during lead time + safety stock  
  where demand during lead time = (monthly_sales / 30) × lead_time_days  
- **suggested_order** = max(0, reorder_point - current_stock)

## ▶️ Quickstart

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the local URL from Streamlit in your browser.