# Source register — Issue #208 v0.1

This register distinguishes primary scholarly foundations from Ario's own prior design record.

1. **Hernán, M. A. & Robins, J. M. — *Causal Inference: What If*.**  
   Author-hosted book PDF: https://miguelhernan.org/s/hernanrobins_WhatIf_2jan25.pdf  
   Relevant assumptions discussed in the book include exchangeability, positivity, consistency, measurement quality, and model specification. This v0.1 lab does not test those assumptions against real data.

2. **Pearl, J. — “The Foundations of Causal Inference.”**  
   *Sociological Methods & Research* (2010). DOI: https://doi.org/10.1111/j.1467-9531.2010.01228.x  
   Provides a structural-equation basis for causal effects and interventions. The current lab implements only a small finite deterministic subset.

3. **Shpitser, I., Richardson, T. S. & Robins, J. M. — “Multivariate Counterfactual Systems and Causal Graphical Models.”**  
   arXiv: https://arxiv.org/abs/2008.06017  
   Discusses causal graphical models, counterfactuals, and identification, including hidden-variable settings. The current lab does not implement the general identification algorithm.

4. **W3C — PROV-DM: The PROV Data Model.**  
   https://www.w3.org/TR/prov-dm/  
   Relevant to the separate provenance/lineage graph. Provenance is not itself an intervention model.

5. **W3C — PROV Constraints.**  
   https://www.w3.org/TR/prov-constraints/  
   Defines validity constraints for provenance instances; it is not a test for real-world causal identification.

6. **Ario repository — W3 critique, “Provenance DAG ≠ identified causal model.”**  
   Existing research branch `research/consensus-sprint-20261116`, file `research/consensus/W3_PROVENANCE_VS_CAUSAL_DAG_CRITIQUE_2026-11-16.md`.  
   GitHub file: https://github.com/SepehrGhanbari/Ario/blob/research/consensus-sprint-20261116/research/consensus/W3_PROVENANCE_VS_CAUSAL_DAG_CRITIQUE_2026-11-16.md  
   This v0.1 lab operationalizes its observational-equivalence counterexample; it does not claim independent external review of the earlier critique.
