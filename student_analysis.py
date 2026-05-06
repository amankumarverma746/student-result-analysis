import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import warnings
warnings.filterwarnings('ignore')

# ── Step 1: Dataset ──
np.random.seed(42)
n = 100
names = [f"Student_{i:03d}" for i in range(1, n+1)]
math    = np.random.randint(20, 100, n)
science = np.random.randint(20, 100, n)
english = np.random.randint(20, 100, n)
avg     = (math + science + english) / 3
result  = ['Pass' if a >= 50 else 'Fail' for a in avg]
grade   = ['A' if a >= 80 else 'B' if a >= 65 else 'C' if a >= 50 else 'F' for a in avg]

df = pd.DataFrame({
    'Student': names, 'Math': math, 'Science': science,
    'English': english, 'Average': avg.round(2),
    'Grade': grade, 'Result': result
})

print("=" * 55)
print("         STUDENT RESULT ANALYSIS SYSTEM")
print("=" * 55)
print(f"\nTotal Students  : {n}")
print(f"Pass            : {df['Result'].value_counts()['Pass']}")
print(f"Fail            : {df['Result'].value_counts()['Fail']}")
print(f"Pass Percentage : {df['Result'].value_counts()['Pass']/n*100:.1f}%")
print("\nSubject-wise Average:")
print(f"  Math    : {df['Math'].mean():.2f}")
print(f"  Science : {df['Science'].mean():.2f}")
print(f"  English : {df['English'].mean():.2f}")
print("\nGrade Distribution:")
print(df['Grade'].value_counts().sort_index().to_string())
print("\nTop 5 Students:")
print(df.nlargest(5, 'Average')[['Student','Math','Science','English','Average','Grade']].to_string(index=False))
print("\nBottom 5 Students:")
print(df.nsmallest(5, 'Average')[['Student','Math','Science','English','Average','Grade']].to_string(index=False))

# ── Step 2: Graphs ──
fig, axes = plt.subplots(3, 2, figsize=(14, 16))
fig.suptitle('Student Result Analysis Dashboard', fontsize=18, fontweight='bold', y=0.98)

# Graph 1 - Pass vs Fail
counts = df['Result'].value_counts()
bars = axes[0,0].bar(counts.index, counts.values, color=['#2ecc71','#e74c3c'], width=0.5, edgecolor='black')
axes[0,0].set_title('Pass vs Fail Distribution', fontweight='bold')
axes[0,0].set_ylabel('Number of Students')
for bar in bars:
    axes[0,0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                   str(int(bar.get_height())), ha='center', fontweight='bold')

# Graph 2 - Grade Distribution
grade_counts = df['Grade'].value_counts().sort_index()
colors_g = ['#f1c40f','#2ecc71','#3498db','#e74c3c']
axes[0,1].pie(grade_counts.values, labels=grade_counts.index, colors=colors_g,
              autopct='%1.1f%%', startangle=140)
axes[0,1].set_title('Grade Distribution', fontweight='bold')

# Graph 3 - Subject Average Comparison
subjects = ['Math', 'Science', 'English']
avgs = [df['Math'].mean(), df['Science'].mean(), df['English'].mean()]
bars2 = axes[1,0].bar(subjects, avgs, color=['#3498db','#9b59b6','#f39c12'], edgecolor='black')
axes[1,0].set_title('Subject-wise Average Marks', fontweight='bold')
axes[1,0].set_ylabel('Average Marks')
axes[1,0].set_ylim(0, 100)
for bar in bars2:
    axes[1,0].text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5,
                   f'{bar.get_height():.1f}', ha='center', fontweight='bold')

# Graph 4 - Marks Distribution Histogram
axes[1,1].hist(df['Math'], bins=10, alpha=0.6, color='#3498db', label='Math', edgecolor='black')
axes[1,1].hist(df['Science'], bins=10, alpha=0.6, color='#9b59b6', label='Science', edgecolor='black')
axes[1,1].hist(df['English'], bins=10, alpha=0.6, color='#f39c12', label='English', edgecolor='black')
axes[1,1].set_title('Marks Distribution by Subject', fontweight='bold')
axes[1,1].set_xlabel('Marks')
axes[1,1].set_ylabel('Number of Students')
axes[1,1].legend()

# Graph 5 - Boxplot
df[['Math','Science','English']].boxplot(ax=axes[2,0], patch_artist=True)
axes[2,0].set_title('Subject-wise Marks Boxplot', fontweight='bold')
axes[2,0].set_ylabel('Marks')

# Graph 6 - Scatter: Math vs Science colored by Result
colors_s = ['#2ecc71' if r == 'Pass' else '#e74c3c' for r in df['Result']]
axes[2,1].scatter(df['Math'], df['Science'], c=colors_s, alpha=0.7, edgecolors='black', s=60)
axes[2,1].set_title('Math vs Science (Pass/Fail)', fontweight='bold')
axes[2,1].set_xlabel('Math Marks')
axes[2,1].set_ylabel('Science Marks')
pass_patch = mpatches.Patch(color='#2ecc71', label='Pass')
fail_patch = mpatches.Patch(color='#e74c3c', label='Fail')
axes[2,1].legend(handles=[pass_patch, fail_patch])

plt.tight_layout()
plt.savefig('result_analysis.png', dpi=150, bbox_inches='tight')
plt.show()
print("\nGraph saved: result_analysis.png")

# ── Step 3: ML Model ──
df['Result_num'] = df['Result'].map({'Pass': 1, 'Fail': 0})
X = df[['Math', 'Science', 'English']]
y = df['Result_num']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
model = LogisticRegression()
model.fit(X_train, y_train)
y_pred = model.predict(X_test)

print("\n" + "=" * 55)
print("              ML MODEL RESULTS")
print("=" * 55)
print(f"Model Accuracy : {accuracy_score(y_test, y_pred)*100:.0f}%")
print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=['Fail','Pass']))
print("Confusion Matrix:")
print(confusion_matrix(y_test, y_pred))

# ── Step 4: Predict New Student ──
print("\n" + "=" * 55)
print("           PREDICT NEW STUDENT RESULT")
print("=" * 55)
new = pd.DataFrame({'Math': [72], 'Science': [65], 'English': [60]})
pred = model.predict(new)
avg_new = (72 + 65 + 60) / 3
grade_new = 'A' if avg_new >= 80 else 'B' if avg_new >= 65 else 'C' if avg_new >= 50 else 'F'
print(f"Math: 72 | Science: 65 | English: 60")
print(f"Average : {avg_new:.2f}")
print(f"Grade   : {grade_new}")
print(f"Result  : {'PASS ✓' if pred[0] == 1 else 'FAIL ✗'}")