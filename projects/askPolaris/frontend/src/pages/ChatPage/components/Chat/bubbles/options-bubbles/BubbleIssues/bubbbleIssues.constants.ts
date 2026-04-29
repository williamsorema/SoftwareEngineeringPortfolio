const issuesCategory = [
    { 
        logo: "devices", 
        text: "Hardware", 
        subcategories: [
            "Desktops & Workstations (NIPR/SIPR)",
            "Laptops",
            "Monitors & Display Issues",
            "Printers & Multi-Function Devices",
            "Mobile Devices (GFE iPhones, iPads)",
            "CAC Readers / Biometric Devices",
            "Peripherals (Keyboards, Mice, Docking Stations)",
            "Secure Storage Devices (Encrypted USBs, Drives)",
            "Hardware Requests & Upgrades",
            "Equipment Turn-In / Disposal (COMSEC/ITAM)"
        ]
    },
    {
        logo: "terminal", 
        text: "Software", 
        subcategories: [
            "NIPRNet / SIPRNet Access Issues",
            "VPN Connectivity (CloudOne, AnyConnect)",
            "Wired Network Port Activation",
            "Wireless Access Issues (Gov Secure, Commercial Wi-Fi)",
            "Network Performance (Latency, Packet Loss)",
            "Firewall / Port Access Request",
            "DNS / DHCP / IP Conflicts",
            "Proxy/Content Filter Issues (BlueCoat, Zscaler)",
            "Cross-Domain Transfer Access / Issues"
        ] 
    },
    { 
        logo: "router", 
        text: "Network & Connectivity", 
        subcategories: [
            "DoD Standard Software/App (Microsoft Office, Adobe, etc.)",
            "Mission Systems (e.g., GCSS-AF, TBMCS, JOPES)",
            "Classified System Software Support",
            "Installation & Configuration Requests",
            "License / Activation Issues",
            "Performance (Lagging, Crashing)",
            "Compatibility Problems (OS or Hardware)",
            "Unauthorized Software Detection",
            "Software Exception / Waiver Request",
            "Mobile Apps"
        ] 
    },
    { 
        logo: "mail", 
        text: "Communication", 
        subcategories: [
            "AFNet Email (Outlook/OWA)",
            "SIPRNet Email / Classified Messaging",
            "DoD365 Collaboration (Teams, OneDrive, SharePoint)",
            "Email Delivery / Send / Receive Issues",
            "Shared Mailbox / DL Management",
            "Encryption / Digital Signature Errors",
            "VoIP/Softphone Setup (Cisco Jabber, etc.)",
            "Mobile Device Email Setup (GFE only)",
            "Calendar & Scheduling Issues",
            "Chat Services (DoD Teams, Signal, etc.)"
        ] 
    },
    { 
        logo: "encrypted", 
        text: "Security & Compliance", 
        subcategories: [
            "Suspicious Email / Phishing Report",
            "Lost / Stolen Device",
            "Unauthorized Device or Software Alerts",
            "Security Incident Reporting (IA Violations, DoDIN)",
            "CAC / PKI Certificate Issues",
            "MFA Authentication Failures",
            "File Encryption / Decryption Help",
            "Secure File Transfer (SAFE, AMRDEC)",
            "Data Spillage Containment & Reporting",
            "Device Sanitization Requests",
            "Role-Based Access Control (RBAC)"
        ] 
    },
    { 
        logo: "passkey", 
        text: "User Accounts & Access", 
        subcategories: [
            "Account Lockout / Login Issues",
            "Password Reset (NIPR/SIPR)",
            "Account Provisioning / Deactivation (New Hire, PCS)",
            "Role / Group Access Requests",
            "CAC Authentication Setup",
            "SIPRNet Token & Access Card Support",
            "Single Sign-On (SSO) Issues",
            "Identity Federation / Cross-System Access",
            "Mobile Device Management (MDM)",
            "Mobile Application Management (MAM)"
        ] 
    },
    { 
        logo: "cloud_upload", 
        text: "Data & Storage", 
        subcategories: [
            "Cloud Storage (OneDrive, SharePoint)",
            "Shared Drives (Network Share Access)",
            "File Recovery / Restore Request",
            "File Permissions / Ownership Changes",
            "Quota Management (Local/Cloud Storage)",
            "Secure Storage / Classified Media Handling",
            "Data Transfer Approvals"
        ] 
    },
    { 
        logo: "manage_accounts", 
        text: "IT Service & Requests", 
        subcategories: [
            "New Equipment Request (GFE)",
            "Software Purchase Request",
            "Temporary Elevated Privileges",
            "Custom Report / Data Pull Request",
            "Configuration Changes (System or App)",
            "Equipment Checkout / Return (Loaners)",
            "Conference Room Tech Setup",
            "IT Support for Classified Briefings/Events"
        ] 
    },
    { 
        logo: "settings_alert", 
        text: "System Issues", 
        subcategories: [
            "Slow or Unresponsive Systems",
            "Application Crashes",
            "OS Errors (BSOD, Kernel Panic)",
            "Login Loop / Desktop Load Failures",
            "Update / Patch Failures",
            "Boot, Sleep, Shutdown Issues"
        ] 
    },
    { 
        logo: "document_scanner", 
        text: "Print & Scanning", 
        subcategories: [
            "Printer Setup & Mapping",
            "Secure Print Configuration",
            "Print Queue Errors / Jammed Jobs",
            "Scanning Issues (PDF, Email Delivery)",
            "Ink / Toner / Maintenance Requests",
            "Printer Offline or Not Found"
        ] 
    },
];

export default issuesCategory;