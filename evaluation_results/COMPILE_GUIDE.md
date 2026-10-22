# Paper Compilation Guide

## Files Provided

### Main Document
- **wifi_scheduler_ton_final.tex** - Main LaTeX document in IEEE/ACM Transactions on Networking format
- **references.bib** - Bibliography file with 16 academic references

### Supporting Documents
- **RESEARCH_SUMMARY.md** - Comprehensive research summary with all results and analysis
- **REPORT.md** - Original experimental report from simulation

### Data Files
- **tables/summary.csv** - Complete statistical summary of all experiments
- **tables/comparisons.csv** - Paired statistical comparisons with significance tests
- **tables/configurations.csv** - Experimental configuration details

### Plot Files
- **plots/*.png** - High-resolution PNG plots for each configuration
- **plots/*.pdf** - Vector PDF plots for publication quality

## Compilation Instructions

### Using LaTeX (Recommended)
```bash
# Navigate to evaluation_results directory
cd evaluation_results

# Compile the document
pdflatex wifi_scheduler_ton_final.tex
bibtex wifi_scheduler_ton_final
pdflatex wifi_scheduler_ton_final.tex
pdflatex wifi_scheduler_ton_final.tex
```

### Using Online LaTeX Editors
1. Upload **wifi_scheduler_ton_final.tex** and **references.bib** to Overleaf or similar service
2. Select IEEE template (IEEEtran is standard)
3. Compile the document

## Document Structure

### IEEE/ACM Transactions on Networking Format
- **Title**: Urgency-Aware Fair Scheduling for Mixed Traffic in Single-AP WiFi Networks
- **Abstract**: 200-word summary of contributions and results
- **Keywords**: WiFi scheduling, deadline-aware scheduling, fairness, real-time traffic
- **Sections**:
  1. Introduction
  2. Related Work
  3. System Model and Problem Formulation
  4. Proposed Algorithm
  5. Experimental Evaluation
  6. Discussion
  7. Conclusion
  8. References

### Key Features
- **IEEEtran document class** for proper formatting
- **Professional tables** with statistical significance indicators
- **Comprehensive citations** to related work
- **Mathematical notation** for algorithm description
- **Statistical rigor** with confidence intervals and effect sizes

## Customization Options

### Author Information
Replace the placeholder author information in the document:
```latex
\author{\IEEEauthorblockN{Your Name}
\IEEEauthorblockA{\textit{Your Department}\\
\textit{Your University}\\
City, Country\\
email@university.edu}}
```

### Adding Plots
To include plots in the document, add:
```latex
\begin{figure}[H]
\centering
\includegraphics[width=0.8\columnwidth]{plots/reference_metrics.png}
\caption{Performance metrics for reference configuration}
\label{fig:reference_metrics}
\end{figure}
```

### Adjusting Tables
The document includes key summary tables. Additional detailed tables can be added using the provided CSV data.

## Publication Strategy

### Target Venues
1. **IEEE Transactions on Mobile Computing** - Algorithmic focus
2. **IEEE/ACM Transactions on Networking** - Networking focus  
3. **IEEE INFOCOM/IEEE SECON** - Conference submission
4. **ACM MobiHoc** - Mobile/wireless focus

### Before Submission
1. **Validate** all experimental claims with statistical tests
2. **Compare** against recent WiFi scheduling papers (2020-2024)
3. **Add** theoretical analysis or optimality proofs if possible
4. **Consider** real-world testbed validation
5. **Expand** related work with more recent citations

### Possible Enhancements
1. **Theoretical Analysis**: Add worst-case complexity analysis
2. **Extended Experiments**: Multi-AP scenarios, uplink scheduling
3. **Comparison with WiFi 6**: OFDMA-based scheduling approaches
4. **Machine Learning**: Adaptive parameter tuning approaches
5. **Energy Efficiency**: Power consumption analysis

## Data Analysis Instructions

### Accessing Raw Results
```python
import pandas as pd

# Load summary statistics
summary = pd.read_csv('tables/summary.csv')

# Load comparisons
comparisons = pd.read_csv('tables/comparisons.csv')

# Load configurations
configs = pd.read_csv('tables/configurations.csv')
```

### Statistical Significance Testing
The document already includes:
- **Bootstrap confidence intervals** (95%, 10,000 repetitions)
- **Paired Wilcoxon signed-rank tests** (p-values with Holm correction)
- **Effect size measures** (Cohen's dz, rank-biserial correlation)

### Plot Generation
Additional plots can be generated from the CSV data using:
```python
import matplotlib.pyplot as plt
import seaborn as sns

# Example: Create comparison plot
plt.figure(figsize=(10, 6))
sns.barplot(data=summary, x='policy', y='rt_miss_fraction')
plt.title('Deadline Miss Fraction by Policy')
plt.savefig('custom_plot.png')
```

## Next Steps for Publication

1. **Review and Revise**: Polish the manuscript based on feedback
2. **Add Figures**: Include key plots from the plots/ directory
3. **Expand References**: Add more recent citations (2020-2024)
4. **Theoretical Analysis**: Add mathematical proofs or bounds
5. **Experimental Validation**: Consider real-world testbed
6. **Submit**: Choose appropriate venue and submit

## Contact and Support

For questions about the experimental setup or results, refer to:
- **simulator.py** - Simulation model implementation
- **schedulers.py** - Scheduling algorithm implementations
- **run_all.py** - Experiment orchestration script

The code includes detailed documentation and unit tests for validation.
