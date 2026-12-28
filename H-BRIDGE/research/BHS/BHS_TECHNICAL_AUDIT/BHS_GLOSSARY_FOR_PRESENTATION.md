# BHS Biometrics & Machine Learning Glossary

A presentation-ready glossary for supervisors, examination committees, and technical defenses:

- **Behavioral Biometrics:** Authentication based on dynamic behavioral habits (how you type and move a mouse) rather than physiological traits (fingerprint, iris) or static credentials (passwords).
- **Keystroke Dynamics:** The measurable timing characteristics of physical keyboard typing, specifically key hold durations and transition intervals.
- **Dwell Time:** The duration (in seconds or milliseconds) that a key remains physically depressed between keydown and keyup events.
- **Flight Time:** The interval between releasing one key and depressing the next key.
- **Key Rollover (Zero Flight):** An event where a typist depresses a second key before releasing the first key, common among high-speed touch-typists.
- **Mouse Kinematics:** The measurement of cursor movements, velocity, acceleration, and trajectory straightness.
- **Enrollment Template:** The baseline profile $(\boldsymbol{\mu}, \boldsymbol{\sigma})$ established from initial verified transactions representing a cardholder's normal behavioral centroid.
- **False Acceptance Rate (FAR):** The percentage of unauthorized impostor access attempts incorrectly approved as genuine cardholders.
- **False Rejection Rate (FRR):** The percentage of legitimate cardholder attempts incorrectly rejected or challenged.
- **Equal Error Rate (EER):** The intersection point where FAR equals FRR, serving as a standardized benchmark for biometric accuracy.
- **ROC-AUC:** Area under the Receiver Operating Characteristic curve, measuring the verifier's ranking capability across all potential decision thresholds.
- **Empirical Bayes Variance Regularization:** A statistical technique that prevents variance collapse on small enrollment sample sizes ($N=3$) by enforcing population-derived variance bounds.
- **User-Independent Universal Verifier:** A machine-learning model trained on relative divergence distances, capable of authenticating new users without requiring individual model retraining.
- **Data Leakage:** An experimental flaw where information from the test set artificially influences the training phase, leading to inflated and non-generalizable performance metrics.
- **GroupKFold Cross-Validation:** A validation protocol where all data from a specific user is isolated to either the training fold or the testing fold, guaranteeing zero subject overlap during evaluation.
