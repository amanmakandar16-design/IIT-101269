import pandas as pd
from pandasql import sqldf

df = pd.read_csv("emp_hdr.csv")
pysqldf = lambda q: sqldf(q, globals())

query_a = """
SELECT *
FROM df
WHERE sal BETWEEN 1500 AND 2000
ORDER BY sal DESC
"""

query_b = """
SELECT *
FROM df
ORDER BY deptno ASC, job ASC, sal DESC
"""

query_c = """
SELECT 
    job,
    COUNT(*) AS emp_count,
    SUM(sal) AS total_sal,
    AVG(sal) AS avg_sal,
    MAX(sal) AS max_sal,
    MIN(sal) AS min_sal
FROM df
GROUP BY job
"""

print("--- A. Employees with salary between 1500 and 2000 (sal DESC) ---")
print(pysqldf(query_a))

print("\n--- B. All employees sorted by deptno ASC, job ASC, sal DESC ---")
print(pysqldf(query_b))

print("\n--- C. Jobwise summary ---")
print(pysqldf(query_c))