# 🐍 Python Guide 4: Pandas for Data Engineering
================================================================================

# 🐍 Python Guide 4: Pandas for Data Engineering

High-performance DataFrame wrangling for ingestion pipelines: deduplication, nullable types, `.str`
vectorization, temporal features, and relational joins.

## 14. Core Pandas Data Engineering Syntax
### 14.1 Ingestion, Concat & Dictionary Conversion (`pd.DataFrame.from_dict`, `pd.concat`)
Creating DataFrames from nested dictionaries and stacking tabular datasets.

```python
import pandas as pd
import numpy as np

# 1. Loading dictionary metadata into DataFrame (orient='index')
metadata = {
    "OpenAI": {"industry": "AI/ML", "founded": 2015},
    "Databricks": {"industry": "Data Analytics", "founded": 2013}
}
df_meta = pd.DataFrame.from_dict(metadata, orient='index').reset_index().rename(columns={'index': 'company_name'})

# 2. Concatenating multiple data sources without index conflicts
df_chunk1 = pd.DataFrame({'article_id': ['ART1', 'ART2'], 'revenue': ['$100M', '$250M']})
df_chunk2 = pd.DataFrame({'article_id': ['ART3'], 'revenue': ['$500M']})
df_articles = pd.concat([df_chunk1, df_chunk2], ignore_index=True)

print("Metadata DataFrame:\n", df_meta)
print("\nConcatenated Articles:\n", df_articles)
```

```text
[Cell Execution Output]
Metadata DataFrame:
   company_name        industry  founded
0       OpenAI           AI/ML     2015
1   Databricks  Data Analytics     2013

Concatenated Articles:
   article_id revenue
0       ART1   $100M
1       ART2   $250M
2       ART3   $500M
```

---

### 14.2 Deduplication & Missing Value Handling (`drop_duplicates`, `fillna`, `notnull`)
Deduplicating primary keys and filtering out missing metrics without dropping valid rows.

```python
df_raw = pd.DataFrame({
    'article_id': ['ART1', 'ART1', 'ART2', 'ART3'],
    'author': ['John Smith', 'John Smith', None, 'Alice'],
    'revenue_M': [100.0, 100.0, np.nan, 300.0]
})

# Deduplicate on article_id
df_clean = df_raw.drop_duplicates(subset=['article_id']).reset_index(drop=True)

# Impute missing author with default fallback
df_clean['author'] = df_clean['author'].fillna('Unknown')

# Filter for valid revenue observations only
df_valid_arr = df_clean[df_clean['revenue_M'].notnull()].reset_index(drop=True)
print("Deduplicated & Filtered Records:\n", df_valid_arr)
```

```text
[Cell Execution Output]
Deduplicated & Filtered Records:
   article_id      author  revenue_M
0       ART1  John Smith      100.0
1       ART3       Alice      300.0
```

---

### 14.3 Type Coercion & Nullable Types (`Int64`, `boolean`, `to_numeric`)
Handling missing values in integer and boolean columns without converting them to floats.

```python
s_raw_numbers = pd.Series(["100", "250", None, "bad_data"])
# Coerce errors to NaN and cast to nullable integer Int64
s_int = pd.to_numeric(s_raw_numbers, errors='coerce').astype('Int64')

s_bool = pd.Series([True, False, None]).astype('boolean')

print("Nullable Int64 Series (preserves <NA>):\n", s_int)
print("\nNullable Boolean Series:\n", s_bool)
```

```text
[Cell Execution Output]
Nullable Int64 Series (preserves <NA>):
 0     100
1     250
2    <NA>
3    <NA>
dtype: Int64

Nullable Boolean Series:
 0     True
1    False
2     <NA>
dtype: boolean
```

---

### 14.4 Vectorized String Operations (`.str`) & Taxonomy Mapping (`.replace`, `.map`)
Standardizing company names and mapping messy category tags into unified taxonomy.

```python
df_messy = pd.DataFrame({
    'company': [' AWS ', 'DeepMind', 'Open AI', 'Unknown Inc'],
    'category': ['Artificial Intelligence', 'Machine Learning', 'Cloud', 'Analytics']
})

company_mapping = {'AWS': 'Amazon Web Services', 'DeepMind': 'Google DeepMind', 'Open AI': 'OpenAI'}
category_mapping = {'Artificial Intelligence': 'AI_ML', 'Machine Learning': 'AI_ML', 'Cloud': 'Cloud_Computing', 'Analytics': 'Data_Analytics'}

# 1. Clean whitespace and replace entity aliases
df_messy['company_clean'] = df_messy['company'].str.strip().replace(company_mapping)

# 2. Map category taxonomy
df_messy['category_clean'] = df_messy['category'].replace(category_mapping)
print(df_messy[['company_clean', 'category_clean']])
```

```text
[Cell Execution Output]
company_clean   category_clean
0  Amazon Web Services            AI_ML
1      Google DeepMind            AI_ML
2               OpenAI  Cloud_Computing
3          Unknown Inc   Data_Analytics
```

---

### 14.5 DateTime Parsing & Temporal Dimensions (`pd.to_datetime`, `.dt`)
Parsing mixed multi-format dates safely and extracting temporal dimensions.

```python
raw_dates = pd.Series(['21-Feb-20', '02/23/2023', '17-02-2022', '2024-11-05'])
dt = pd.to_datetime(raw_dates, format='mixed', dayfirst=False, utc=True, errors='coerce')

df_time = pd.DataFrame({
    'raw_date': raw_dates,
    'date_clean': dt.dt.strftime('%d-%m-%Y'),
    'year': dt.dt.year.astype('Int64'),
    'quarter': dt.dt.quarter.astype('Int64'),
    'month': dt.dt.month.astype('Int64'),
    'year_month': dt.dt.strftime('%Y-%m')
})
print(df_time)
```

```text
[Cell Execution Output]
raw_date  date_clean  year  quarter  month year_month
0   21-Feb-20  21-02-2020  2020        1      2    2020-02
1  02/23/2023  23-02-2023  2023        1      2    2023-02
2  17-02-2022  17-02-2022  2022        1      2    2022-02
3  2024-11-05  05-11-2024  2024        4     11    2024-11
```

---

### 14.6 Row-Wise Multi-Column Apply (`df.apply(axis=1)`)
Performing currency conversions and dynamic calculations combining multiple columns.

```python
df_financials = pd.DataFrame({
    'amount': [100.0, 200.0, 30000.0],
    'currency': ['GBP', 'EUR', 'JPY']
})
fx_rates = {'USD': 1.0, 'GBP': 1.27, 'EUR': 1.10, 'JPY': 1 / 150}

# Apply row-by-row across axis=1
df_financials['usd_amount'] = df_financials.apply(
    lambda r: r['amount'] * fx_rates.get(r['currency'], 1.0),
    axis=1
)
df_financials['usd_amount_M'] = (df_financials['usd_amount'] / 1e6).round(2)
print(df_financials)
```

```text
[Cell Execution Output]
amount currency  usd_amount  usd_amount_M
0    100.0      GBP       127.0           0.0
1    200.0      EUR       220.0           0.0
2  30000.0      JPY       200.0           0.0
```

---

### 14.7 Relational Merging (`pd.merge`)
Left-joining articles with company metadata and computing derived features.

```python
df_arts = pd.DataFrame({
    'article_id': ['A1', 'A2', 'A3'],
    'company_name_clean': ['OpenAI', 'Databricks', 'Cohere'],
    'pub_year': [2024, 2023, 2022]
})
df_comps = pd.DataFrame({
    'company_name': ['OpenAI', 'Databricks'],
    'industry': ['AI/ML', 'Data Analytics'],
    'founded_year': [2015, 2013]
})

# Left join preserving all articles
merged = pd.merge(
    df_arts,
    df_comps,
    left_on='company_name_clean',
    right_on='company_name',
    how='left'
).drop(columns=['company_name'])

merged['company_age'] = (merged['pub_year'] - merged['founded_year']).astype('Int64')
print(merged)
```

```text
[Cell Execution Output]
article_id company_name_clean  pub_year        industry  founded_year  \
0         A1             OpenAI      2024           AI/ML        2015.0   
1         A2         Databricks      2023  Data Analytics        2013.0   
2         A3             Cohere      2022             NaN           NaN   

   company_age  
0            9  
1           10  
2         <NA>
```

---

### 14.8 GroupBy & Named Aggregations (`groupby().agg(...)`)
Computing business summaries with clean, explicit column names in a single operation.

```python
df_arr = pd.DataFrame({
    'company': ['OpenAI', 'OpenAI', 'Databricks', 'Databricks'],
    'quarter': ['Q1', 'Q2', 'Q1', 'Q2'],
    'arr_M': [1000, 1300, 800, 950]
})

summary = df_arr.groupby('company').agg(
    obs_count=('arr_M', 'count'),
    latest_arr=('arr_M', 'last'),
    avg_arr=('arr_M', 'mean'),
    peak_arr=('arr_M', 'max')
).reset_index()
print(summary)
```

```text
[Cell Execution Output]
company  obs_count  latest_arr  avg_arr  peak_arr
0  Databricks          2         950    875.0       950
1      OpenAI          2        1300   1150.0      1300
```

---

### 14.9 Multi-Condition Boolean Masking
Complex filtering with combined conditions (`&`, `|`) for downstream dataset extraction.

```python
df_market = pd.DataFrame({
    'company': ['OpenAI', 'Databricks', 'Legacy Corp', 'Startup Alpha'],
    'category': ['AI_ML', 'Data_Analytics', 'Legacy', 'AI_ML'],
    'year': [2023, 2024, 2021, 2023],
    'arr_usd_M': [1300, 950, 40, 25]
})

# Business rule: Category is AI_ML or Data_Analytics, Year between 2022 and 2024, ARR > 50M
ai_mask = (
    ((df_market['category'] == 'AI_ML') | (df_market['category'] == 'Data_Analytics')) &
    (df_market['year'] >= 2022) &
    (df_market['arr_usd_M'] > 50)
)

filtered_market = df_market[ai_mask].reset_index(drop=True)
print("Filtered AI & Data Scale Companies:\n", filtered_market)
```

```text
[Cell Execution Output]
Filtered AI & Data Scale Companies:
       company        category  year  arr_usd_M
0      OpenAI           AI_ML  2023       1300
1  Databricks  Data_Analytics  2024        950
```

---
