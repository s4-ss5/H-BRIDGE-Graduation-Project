"""
report_references.py
Complete IEEE References for the H-BRIDGE Graduation Project Report.
Matches the authoritative bibliography from HBRIDGE_Graduation_Project_Report_FINAL.pdf.
"""

from reportlab.platypus import Paragraph, Spacer, PageBreak, HRFlowable
from report_styles import PRIMARY, BookmarkFlowable

def build_references(styles, page_tracker):
    story = []

    story.append(BookmarkFlowable("ref_start", page_tracker))
    story.append(Paragraph("REFERENCES", styles["ChapterHeading"]))
    story.append(Paragraph("Authoritative Academic &amp; Industry Citations (IEEE Citation Standard)", styles["ChapterSub"]))
    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=14))

    references_list = [
        "[1] T. Marian, H. Weatherspoon, K.-S. Lee, and A. Sagar, \"Fmeter: Extracting indexable low-level system signatures by counting kernel function calls,\" in <i>Proc. Middleware 2012</i>, Springer, 2012, pp. 81–100, doi: 10.1007/978-3-642-35170-9_5.",
        "[2] G. Pannell and H. Ashman, \"Anomaly detection over user profiles for intrusion detection,\" School of Computer and Information Science, Edith Cowan University, Perth, Australia, 2010, doi: 10.4225/75/57b6744d34782.",
        "[3] P. A. Legg, O. Buckley, M. Goldsmith, and S. Creese, \"Automated insider threat detection system using user and role-based profile assessment,\" <i>IEEE Syst. J.</i>, vol. 11, no. 2, pp. 503–512, 2017, doi: 10.1109/JSYST.2015.2438442.",
        "[4] T. Laor et al., \"DRAWNAPART: A device identification technique based on remote GPU fingerprinting,\" in <i>Proc. Network and Distributed System Security (NDSS) Symp.</i>, 2022, doi: 10.14722/ndss.2022.24093.",
        "[5] M. Botvinnik, T. Laor, T. Rokicki, C. Maurice, and Y. Oren, \"The finger in the power: How to fingerprint PCs by monitoring their power consumption,\" in <i>Proc. DIMVA</i>, 2023, doi: 10.1007/978-3-031-35504-2_2.",
        "[6] J. Roth, X. Liu, and D. Metaxas, \"On continuous user authentication via typing behavior,\" <i>IEEE Trans. Image Process.</i>, vol. 23, no. 10, pp. 4611–4624, 2014, doi: 10.1109/TIP.2014.2348802.",
        "[7] M. L. Brocardo, I. Traore, and I. Woungang, \"Toward a framework for continuous authentication using stylometry,\" in <i>Proc. IEEE Int. Conf. Advanced Information Networking and Applications (AINA)</i>, 2014, doi: 10.1109/AINA.2014.18.",
        "[8] H. Gamboa and A. Fred, \"A behavioral biometric system based on human-computer interaction,\" in <i>Biometric Technology for Human Identification</i>, vol. 5404, SPIE, 2004, pp. 381–392, doi: 10.1117/12.542625.",
        "[9] V. H. Podapati, D. Nigam, and S. Das, \"SoK: A systematic review of context- and behavior-aware adaptive authentication in mobile environments,\" arXiv:2507.21101, 2025. [Online]. Available: https://arxiv.org/abs/2507.21101",
        "[10] S. Lantzos, I. Syrigos, A. Apostolaras, and T. Korakis, \"Continuous behavioral authentication via multi-expert BERT log analysis for secure data sharing,\" arXiv:2606.21900v2, 2026. [Online]. Available: https://arxiv.org/abs/2606.21900",
        "[11] S. Aneja, N. Aneja, and M. S. Islam, \"IoT device fingerprint using deep learning,\" in <i>Proc. IEEE Int. Conf. Internet of Things and Intelligence System (IOTAIS)</i>, 2018, doi: 10.1109/IOTAIS.2018.8600824.",
        "[12] C. Shen, Z. Cai, X. Guan, Y. Du, and R. A. Maxion, \"User authentication through mouse dynamics,\" <i>IEEE Trans. Inf. Forensics Security</i>, vol. 8, no. 1, pp. 16–30, 2013, doi: 10.1109/TIFS.2012.2223677.",
        "[13] A. S. Uluagac, S. V. Radhakrishnan, C. Corbett, A. Baca, and R. Beyah, \"A passive technique for fingerprinting wireless devices with wired-side observations,\" in <i>Proc. IEEE Conf. Communications and Network Security (CNS)</i>, 2013, pp. 305–313, doi: 10.1109/CNS.2013.6682720.",
        "[14] K. S. Killourhy and R. A. Maxion, \"Comparing anomaly-detection algorithms for keystroke dynamics,\" in <i>Proc. IEEE/IFIP Int. Conf. Dependable Systems and Networks (DSN)</i>, 2009, pp. 125–134, doi: 10.1109/DSN.2009.5270346.",
        "[15] M. Abramson and D. W. Aha, \"User authentication from web browsing behavior,\" in <i>Proc. 26th Int. Florida Artificial Intelligence Research Society Conf. (FLAIRS)</i>, 2013.",
        "[16] B. Bezawada, M. Bachani, J. Peterson, H. Shirazi, I. Ray, and I. Ray, \"Behavioral fingerprinting of IoT devices,\" in <i>Proc. Workshop on Attacks and Solutions in Hardware Security</i>, ACM, 2018, pp. 41–50, doi: 10.1145/3266444.3266452.",
        "[17] Javelin Strategy &amp; Research, \"2026 Identity Fraud Study: The Illusion of Progress,\" Javelin Strategy &amp; Research, Research Report, Apr. 2026. [Online]. Available: https://javelinstrategy.com/research/2026-identity-fraud-study",
        "[18] Federal Bureau of Investigation (FBI), Internet Crime Complaint Center (IC3), \"2025 Internet Crime Report,\" Federal Bureau of Investigation, Washington, D.C., Annual Report, 2026. [Online]. Available: https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf",
        "[19] Signifyd, \"State of Fraud Report 2026: The Rise of AI-Industrialized Account Takeover,\" Signifyd Enterprise Fraud Intelligence, Annual Report, 2026. [Online]. Available: https://www.signifyd.com/resources/reports/state-of-fraud-2026",
        "[20] World Wide Web Consortium (W3C) and FIDO Alliance, \"Web Authentication: An API for accessing Public Key Credentials Level 2 (WebAuthn) &amp; Client to Authenticator Protocol (CTAP),\" W3C Recommendation / FIDO Alliance Proposed Standard, 2021. [Online]. Available: https://www.w3.org/TR/webauthn-2/",
        "[21] Distributed Management Task Force (DMTF), \"System Management BIOS (SMBIOS) Reference Specification,\" DSP0134, Version 3.7.0, 2023. [Online]. Available: https://www.dmtf.org/standards/smbios",
        "[22] Trusted Computing Group (TCG), \"TPM 2.0 Library Specification: Architecture,\" TCG Published Specification, Revision 01.59, 2019. [Online]. Available: https://trustedcomputinggroup.org/resource/tpm-library-specification/",
        "[23] F. Pedregosa et al., \"Scikit-learn: Machine Learning in Python,\" <i>Journal of Machine Learning Research (JMLR)</i>, vol. 12, pp. 2825–2830, 2011.",
        "[24] S. Ramírez-Gallego et al., \"Data intrinsic problems in high-dimensional classification: A study on the effect of feature selection and dimensionality reduction,\" <i>Information Sciences</i>, vol. 408, pp. 218–231, 2017.",
        "[25] Mendeley Data, \"Behaviour Biometrics Dataset,\" Mendeley Data, V1, 2021, doi: 10.17632/fnf8b85kr6.1. [Online]. Available: https://data.mendeley.com/datasets/fnf8b85kr6/1",
        "[26] European Banking Authority (EBA), \"Regulatory Technical Standards on strong customer authentication and secure communication under Directive (EU) 2015/2366 (PSD2),\" Commission Delegated Regulation (EU) 2018/389, 2018. [Online]. Available: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32018R0389",
        "[27] National Institute of Standards and Technology (NIST), \"Digital Identity Guidelines: Authentication and Lifecycle Management,\" NIST Special Publication 800-63B, U.S. Department of Commerce, 2017 (updated 2020), doi: 10.6028/NIST.SP.800-63b.",
        "[28] Federal Financial Institutions Examination Council (FFIEC), \"Authentication and Access to Financial Institution Services and Systems,\" FFIEC Guidance, Washington, D.C., Aug. 2021.",
        "[29] S. Josefsson and I. Liusvaara, \"Edwards-Curve Digital Signature Algorithm (EdDSA),\" RFC 8032, Internet Engineering Task Force (IETF), Jan. 2017, doi: 10.17487/RFC8032.",
        "[30] C. E. Shannon, \"A mathematical theory of communication,\" <i>Bell System Technical Journal</i>, vol. 27, no. 3, pp. 379–423, 1948, doi: 10.1002/j.1538-7305.1948.tb01338.x."
    ]

    for ref in references_list:
        story.append(Paragraph(ref, styles["ReferenceItem"]))

    return story
