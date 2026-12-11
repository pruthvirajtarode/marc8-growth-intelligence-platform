"""Complete CANVASA Services Catalogue & Evidence-Based Service Recommendation Engine.

Incorporates all 4 CANVASA service divisions, 27 sub-categories, and full service
descriptions from CANVASA - Services List.pdf and CANVASA - Detailed Portfolio.pdf.
"""

from typing import Any, Dict, List, Optional

CANVASA_DIVISIONS: List[Dict[str, Any]] = [
    {
        "id": "ai_automations",
        "number": 1,
        "name": "AI Automations",
        "color": "#FBC02D",
        "scope": (
            "Conversational & Vernacular Voice AI, Multi-Agent Orchestration, "
            "Private Enterprise RAG, Webhook/API Workflow & ERP Automation, "
            "AI Content Pipelines, and Managed LLMOps."
        ),
        "categories": [
            {
                "code": "1.1",
                "name": "Conversational AI, Vernacular Voice Agents & Customer Support",
                "services": [
                    {"name": "AI Chatbots", "description": "Custom conversational bots deployed across websites and messaging channels."},
                    {"name": "AI Customer Support Systems", "description": "Automated 24/7 customer query resolution and support ticketing."},
                    {"name": "Multilingual & Vernacular AI Voice Callers", "description": "Low-latency inbound and outbound telephony/IVR voice agents fluent in Hindi, Marathi, English, and regional Indian languages for lead qualification, appointment booking, and payment follow-ups."},
                    {"name": "E-Commerce COD Verification & NDR Resolution Bots", "description": "Automated voice and WhatsApp calling agents that verify Cash-on-Delivery orders and resolve Non-Delivery Reports (NDR) in real time to reduce Return-to-Origin (RTO) losses."},
                ],
            },
            {
                "code": "1.2",
                "name": "Autonomous Multi-Agent Orchestration & Enterprise RAG",
                "services": [
                    {"name": "Autonomous Research & Operations Multi-Agent Pipelines", "description": "Collaborative agentic workflows (via LangGraph, CrewAI, and Model Context Protocol) for autonomous competitor price monitoring, vendor procurement, market research, and report synthesis with human-in-the-loop (HITL) approval gates."},
                    {"name": "Cross-Platform Agentic Execution", "description": "Intelligent systems that parse unstructured emails and documents, classify intent, query databases, and execute actions across ERPs, CRMs, and Slack/Teams."},
                    {"name": "Enterprise RAG & Internal Knowledge Copilots", "description": "Secure vector database architectures indexing private corporate PDFs, HR policies, legal contracts, and SOPs for zero-hallucination internal querying."},
                    {"name": "Custom Domain-Specific LLM Fine-Tuning", "description": "Fine-tuning open-weight models on proprietary client datasets for regulated industries requiring private-cloud or on-premise data sovereignty."},
                ],
            },
            {
                "code": "1.3",
                "name": "Webhook/API Workflow, CRM, Finance & HR Automation",
                "services": [
                    {"name": "Business Workflow Automation", "description": "End-to-end operational process automation to eliminate manual bottlenecks."},
                    {"name": "CRM Pipeline & Lifecycle Automation", "description": "Automated CRM data routing, lead scoring, and behavioral lifecycle triggers."},
                    {"name": "Automated Lead Generation Systems", "description": "AI-driven prospect capture and automated qualification pipelines."},
                    {"name": "Cross-Platform Marketing Automation Architecture", "description": "Technical webhook/API orchestration and AI-triggered behavioral funnel routing across email, SMS, and WhatsApp infrastructure."},
                    {"name": "Intelligent Document Processing (IDP) & Finance Reconciliation", "description": "Automated invoice, receipt, and PO extraction from email/WhatsApp synced directly into Tally, Zoho Books, or SAP for GST and accounting reconciliation."},
                    {"name": "Automated Proposal, RFP & Contract Generation", "description": "Systems that ingest discovery call transcripts to automatically draft scoped proposals, SLAs, and invoices."},
                    {"name": "HR, Recruitment & Onboarding Automation", "description": "AI resume screening, autonomous voice/video first-round candidate interviews, and automated employee tool/training provisioning."},
                ],
            },
            {
                "code": "1.4",
                "name": "AI Content & Multi-Platform Distribution Pipelines",
                "services": [
                    {"name": "AI Content Creation", "description": "Generative AI asset production for scalable marketing operations."},
                    {"name": "AI-Assisted Content Workflows", "description": "Automated content ideation, drafting, and content repurposing systems."},
                    {"name": "Automated Content Planning & Distribution Systems", "description": "Scheduled multi-platform distribution pipelines and automated editorial planning systems."},
                ],
            },
            {
                "code": "1.5",
                "name": "AI/ML Engineering, Behavioral Intelligence & Managed LLMOps",
                "services": [
                    {"name": "AI/ML Smart Feature Integration", "description": "Embedding machine learning capabilities and smart features into web and mobile applications."},
                    {"name": "Data Analytics Dashboards & Automated Reports", "description": "Custom business intelligence dashboards and automated reporting systems."},
                    {"name": "User Behavior Tracking & Optimization Systems", "description": "Behavioral telemetry to track and optimize in-app and on-site user journeys."},
                    {"name": "AI Readiness Audits & ROI Blueprinting", "description": "Paid discovery engagements mapping manual bottlenecks, time/cost savings, and phased automation architectures."},
                    {"name": "Managed LLMOps & Token Cost Optimization Retainers", "description": "Ongoing monitoring for prompt injection, model drift, API latency, semantic caching, and LLM token cost reduction."},
                ],
            },
        ],
    },
    {
        "id": "web_app_development",
        "number": 2,
        "name": "Web & App Development",
        "color": "#0095D9",
        "scope": (
            "Native/cross-platform & vertical mobile apps, custom/CMS web & SaaS platforms, "
            "vertical web portals, composable/WhatsApp/ONDC commerce, product UI/UX, "
            "cloud DevOps, cybersecurity/DPDP compliance, and technical maintenance."
        ),
        "categories": [
            {
                "code": "2.1",
                "name": "Mobile Application, Vertical App Templates & PWA Engineering",
                "services": [
                    {"name": "Android App Development", "description": "Native and custom Android mobile applications."},
                    {"name": "iOS App Development", "description": "Native and custom iOS mobile applications."},
                    {"name": "Flutter App Development", "description": "Cross-platform mobile application engineering."},
                    {"name": "E-Commerce Mobile Apps", "description": "Dedicated mobile shopping and storefront applications."},
                    {"name": "Custom App Solutions", "description": "Bespoke mobile applications engineered with multi-platform compatibility."},
                    {"name": "Industry-Specific Mobile App Templates & Custom Builds", "description": "Pre-architected vertical mobile apps for food/café delivery (Foodi, FoodieGo, CafeNest), grocery (FreshKart), D2C retail (MOYA), travel (Wanderly, TripEase), fitness (FitLife), personal finance/UPI (FinTrack, PayMate), recipes (TastyHub), and events (EventHub)."},
                    {"name": "Offline-First Progressive Web Apps (PWAs)", "description": "Lightweight, installable web apps engineered for low-bandwidth, budget-smartphone users in Tier-2 and Tier-3 markets without Play Store friction."},
                ],
            },
            {
                "code": "2.2",
                "name": "Website, CMS, Vertical Web Portals, SaaS & Rapid MVP Development",
                "services": [
                    {"name": "Custom Website Development", "description": "Basic (5–8 pages), Pro (8–15 pages), and Enterprise-grade custom websites."},
                    {"name": "WordPress CMS & Standalone Landing Page Development", "description": "Custom WordPress website builds and high-speed standalone landing pages and web funnels."},
                    {"name": "Industry-Specific Web Portals & Booking Engines", "description": "Custom vertical web platforms for restaurants/cafés, real estate (Findora property search), fitness/gyms, travel/tourism booking engines, and beauty salons."},
                    {"name": "Enterprise Web Applications & SaaS Platforms", "description": "High-traffic, custom-featured web applications and software-as-a-service platforms."},
                    {"name": "SEO-Friendly Web Architecture", "description": "Clean, semantic code structures built for search engine crawlability."},
                    {"name": "Low-Code / No-Code Rapid Startup MVPs", "description": "Fast-track 2-to-4 week investor-ready prototypes using FlutterFlow, Bubble, Webflow, and Supabase."},
                    {"name": "Custom Internal Operations Portals", "description": "Rapid assembly of internal CRUD apps, inventory trackers, and field-force management dashboards via Retool, Appsmith, or Glide."},
                ],
            },
            {
                "code": "2.3",
                "name": "Storefront E-Commerce, Composable Architecture, WhatsApp Commerce & ONDC",
                "services": [
                    {"name": "Custom E-Commerce & Shopify Storefront Solutions", "description": "Scalable online stores, standard Shopify storefront development, and custom e-commerce shopping portals."},
                    {"name": "WhatsApp Mini-Apps & In-Chat Checkout Architecture", "description": "Native product catalogs, automated appointment/seat booking, and instant UPI checkout built directly inside WhatsApp via the WhatsApp Business API."},
                    {"name": "ONDC Onboarding & Custom Node Integration", "description": "Technical integration enabling Indian retail, F&B, and agriculture merchants to sell across the Open Network for Digital Commerce."},
                    {"name": "Headless Composable Commerce", "description": "Decoupled high-speed frontends (Next.js/Astro) paired with Shopify Hydrogen, Medusa, or WooCommerce backends."},
                    {"name": "Phygital (QR/NFC) & IoT Hardware-Software Bridges", "description": "Smart table-ordering, digital warranty registration, anti-counterfeit QR verification, and POS middleware integrations."},
                ],
            },
            {
                "code": "2.4",
                "name": "Product UI/UX & Conversion Interface Design",
                "services": [
                    {"name": "Mobile & Web Application UI/UX Design", "description": "User-centered interface prototyping and product design using Figma."},
                    {"name": "Conversion-Focused Landing Page UI Design", "description": "Simple to advanced high-converting landing page interface layouts."},
                    {"name": "Responsive Cross-Device Design", "description": "Mobile-friendly, adaptive layouts across all screen sizes."},
                ],
            },
            {
                "code": "2.5",
                "name": "Core Full-Stack, API & Legacy Modernization Engineering",
                "services": [
                    {"name": "Frontend Engineering", "description": "Client-side development using HTML5, CSS3, JavaScript, React, and Next.js."},
                    {"name": "Backend & Database Architecture", "description": "Server-side and database engineering using Node.js, PHP, Laravel, MySQL, and MongoDB."},
                    {"name": "Admin Panels & Enterprise Dashboards", "description": "Simple to enterprise-level internal management dashboards."},
                    {"name": "Custom API & Third-Party Integrations", "description": "RESTful API development and external software integrations."},
                    {"name": "Secure Payment Gateway Integration", "description": "Domestic and international checkout and payment processing setups."},
                    {"name": "Legacy Desktop-to-Cloud ERP Modernization", "description": "Refactoring outdated offline software and monolithic databases into cloud-native architectures with mobile access."},
                ],
            },
            {
                "code": "2.6",
                "name": "Cloud Infrastructure, DevOps, Security, Compliance & QA",
                "services": [
                    {"name": "Cloud Hosting & Deployment Setup", "description": "Server configuration and cloud deployment using AWS, Docker, and Git."},
                    {"name": "CI/CD Pipelines & Microservices Architecture", "description": "Automated deployment pipelines, microservices scaling, and server load optimization."},
                    {"name": "Website Speed & Performance Optimization", "description": "Page load acceleration and system performance tuning."},
                    {"name": "Advanced Cybersecurity & Data Protection", "description": "Secure coding practices and application security hardening."},
                    {"name": "Software Testing, QA & Stress Testing", "description": "Complete functionality testing, bug fixing, cross-device/browser checks, and load stress testing."},
                    {"name": "Cloud FinOps (Server Cost Optimization)", "description": "Architectural audits to cut monthly AWS/GCP/Azure cloud hosting bills by 30%–50%."},
                    {"name": "DPDP Act, GDPR & WCAG 2.2 Compliance Engineering", "description": "Technical consent management engines, data localization, automated data-deletion workflows, and digital accessibility compliance."},
                    {"name": "VAPT (Vulnerability Assessment & Penetration Testing)", "description": "Formal security auditing and OWASP Top 10 remediation for enterprise and government/civic deployments."},
                ],
            },
            {
                "code": "2.7",
                "name": "Technical Consulting & Post-Launch Maintenance",
                "services": [
                    {"name": "System Architecture, Feature Benchmarking & Technical Roadmapping", "description": "Scalability consultation, technical competitor feature benchmarking, engineering workflow recommendations, and long-term tech roadmaps."},
                    {"name": "Ongoing Website & System Maintenance", "description": "Post-launch technical support (1 to 6+ months), continuous system monitoring, bug fixes, and feature upgrades."},
                ],
            },
        ],
    },
    {
        "id": "performance_growth_marketing",
        "number": 3,
        "name": "Performance & Growth Marketing",
        "color": "#E41759",
        "scope": (
            "Paid media/PPC, Q-Commerce & marketplace scaling, CRO & A/B testing, "
            "pixel/server-side tracking & CDP engineering, ASO, direct-response campaign "
            "execution, conversion copywriting, and growth analytics/consulting."
        ),
        "categories": [
            {
                "code": "3.1",
                "name": "Paid Media, PPC & Programmatic Advertising",
                "services": [
                    {"name": "Meta Ads, Google Ads, YouTube Ads & LinkedIn Ads", "description": "Full-funnel paid user acquisition and targeted B2B/B2C advertising across Meta, Google Search/Display, YouTube, and LinkedIn."},
                    {"name": "Retargeting Ads & PPC Campaigns", "description": "Pixel-based remarketing and high-intent PPC bidding campaigns to capture warm traffic."},
                    {"name": "Programmatic, Connected TV (CTV) & OTT Media Buying", "description": "Performance video and audio ad buying across JioCinema, Disney+ Hotstar, YouTube CTV, and Spotify."},
                    {"name": "Tier-2/Tier-3 Vernacular Ad Scaling", "description": "Native paid media campaigns across regional platforms (ShareChat, Moj, Dailyhunt)."},
                ],
            },
            {
                "code": "3.2",
                "name": "E-Commerce, Quick-Commerce & Marketplace Performance",
                "services": [
                    {"name": "Shopify Marketing", "description": "Paid and retention growth scaling for Shopify storefronts."},
                    {"name": "Amazon Marketing", "description": "Sponsored brand and product ad scaling on Amazon."},
                    {"name": "Marketplace Optimization & Product Ads", "description": "Catalog feed optimization and dynamic product advertising."},
                    {"name": "Quick-Commerce (Q-Commerce) Retail Media Ads", "description": "Sponsored listing bidding, dark-store visibility optimization, and digital shelf management on Blinkit, Zepto, Swiggy Instamart, and Flipkart Minutes."},
                    {"name": "Vertical & B2B Marketplace Performance", "description": "Specialized ad and catalog scaling across Nykaa, Myntra, Meesho, Ajio, IndiaMART, and TradeIndia."},
                ],
            },
            {
                "code": "3.3",
                "name": "Conversion Rate Optimization (CRO), Tracking Infrastructure & Retention Engineering",
                "services": [
                    {"name": "Sales Funnel Building", "description": "End-to-end acquisition and lead-generation funnel strategy and setup."},
                    {"name": "Conversion Marketing & CRO", "description": "Funnel conversion rate optimization across web and e-commerce journeys."},
                    {"name": "Multi-Variable A/B Testing & Split-Testing", "description": "Systematic split-testing across ad creatives, target audiences, landing page copy structures, and viral hooks."},
                    {"name": "Audience Targeting Strategy", "description": "Analytics-backed buyer persona segmentation and ad targeting."},
                    {"name": "Standard Pixel & Conversion Tracking Setup", "description": "Foundational ad pixel installation (Meta Pixel, Google Analytics/Tags) and funnel event tracking."},
                    {"name": "Server-Side Tracking & Signal Recovery", "description": "Implementing Meta Conversions API (CAPI) and Google Tag Manager (GTM) Server-Side to bypass ad-blockers and iOS privacy loss."},
                    {"name": "Customer Data Platform (CDP) Implementation", "description": "End-to-end setup of CleverTap, WebEngage, MoEngage, or Klaviyo for unified behavioral lifecycle management."},
                    {"name": "Retention Engineering & CLTV Maximization", "description": "RFM cohort segmentation, churn prevention flows, and VIP loyalty optimization."},
                    {"name": "COD-to-Prepaid Checkout Optimization", "description": "Dynamic UPI discounts, checkout nudges, and trust-badge experimentation to reduce cash-on-delivery reliance."},
                ],
            },
            {
                "code": "3.4",
                "name": "App Store Optimization (ASO) & Mobile Growth Loops",
                "services": [
                    {"name": "ASO & Paid App Acquisition", "description": "Play Store and App Store keyword ranking, screenshot conversion testing, Apple Search Ads, and Google Universal App Campaigns (UAC)."},
                    {"name": "Deep-Linking & Mobile Attribution Engineering", "description": "Implementing AppsFlyer, Branch, or Adjust to track install-to-purchase cohorts and prevent mobile funnel drop-off."},
                ],
            },
            {
                "code": "3.5",
                "name": "Direct-Response Messaging Execution & B2B Outbound (RevOps)",
                "services": [
                    {"name": "Email Campaign Management & Sequence Execution", "description": "Audience list segmentation, promotional email deployment, and 4-to-8+ step automated drip campaign execution."},
                    {"name": "WhatsApp Marketing Campaigns", "description": "Direct broadcast campaign management and promotional messaging execution."},
                    {"name": "SMS Marketing Campaigns", "description": "Mobile text alert and promotional broadcast execution."},
                    {"name": "Newsletter Campaign Management", "description": "Audience retention and monetization newsletter scheduling and deployment."},
                    {"name": "Programmatic B2B Prospecting & ABM Workflows", "description": "Automated lead enrichment using Clay, Apollo, and LinkedIn Sales Navigator based on hiring, funding, and tech-stack buying signals."},
                    {"name": "Cold Outbound Infrastructure & Deliverability Engineering", "description": "Secondary domain provisioning, DNS authentication (SPF, DKIM, DMARC), inbox warm-up pools, and multi-channel B2B outreach."},
                ],
            },
            {
                "code": "3.6",
                "name": "Direct-Response & High-Converting Sales Copywriting",
                "services": [
                    {"name": "Paid Ad Copywriting", "description": "Basic to advanced conversion copywriting for Meta, Google, and retargeting ads."},
                    {"name": "Conversion Sales Funnel, Launch & Webinar Copywriting", "description": "Persuasive direct-response copy for paid traffic landing pages, sales pages, webinars/events, and product launches."},
                    {"name": "Email Sequence & Promotional Campaign Copywriting", "description": "Conversion-focused copywriting for 1-to-10+ step automated email sequences, promotional broadcasts, and retargeting flows."},
                ],
            },
            {
                "code": "3.7",
                "name": "Business Growth Consulting, Market Intelligence & ROI Analytics",
                "services": [
                    {"name": "Startup & Business Growth Consulting", "description": "Strategic consulting and scaling frameworks for startups and enterprises."},
                    {"name": "Market, Paid & Organic Growth Competitor Intelligence", "description": "Basic to advanced competitor benchmarking across market positioning, ad spend, content, and organic growth channels."},
                    {"name": "Paid Media & Growth Performance Analytics", "description": "Weekly, bi-weekly, and monthly campaign ROI reporting, conversion insights, and data-driven scaling strategy consultations."},
                ],
            },
        ],
    },
    {
        "id": "branding_digital_marketing",
        "number": 4,
        "name": "Branding & Digital Marketing",
        "color": "#0B1933",
        "scope": (
            "Brand identity & sonic systems, graphic/ad/packaging/3D design, "
            "print/offline marketing, organic SMM & owned communities, "
            "traditional/AI SEO (GEO/pSEO), editorial content & personal branding, "
            "on-location/studio video & AI avatar production, and influencer/UGC/ORM."
        ),
        "categories": [
            {
                "code": "4.1",
                "name": "Brand Strategy, Visual Identity & Sonic Branding",
                "services": [
                    {"name": "Multi-Concept Logo Design", "description": "Creation of 2 to multiple custom logo concepts and mark refinements."},
                    {"name": "Complete Brand Identity & Guidelines", "description": "Color palettes, font selection, visual consistency systems, and brand guideline rulebooks."},
                    {"name": "Brand Positioning, Storytelling & Content Strategy", "description": "Core brand narrative, voice development, and strategic brand positioning."},
                    {"name": "Creative Direction for Campaigns", "description": "High-level creative direction and continuous trend research for brand campaigns."},
                    {"name": "Sonic Identity & Audio Branding", "description": "Custom signature brand tunes, whistle mnemonics, app notification sounds, and podcast audio intros."},
                ],
            },
            {
                "code": "4.2",
                "name": "Graphic Design, Paid Ad Visuals, Corporate Collateral, Packaging & 3D/Motion",
                "services": [
                    {"name": "Social Media Graphic Design", "description": "Custom post designs (10–30+/month), story designs (5–30/month), and storytelling carousel layouts."},
                    {"name": "Marketing, Paid Ad & Interactive Creatives", "description": "Conversion-focused Meta and Google ad creatives, static/dynamic banners, posters, flyers, and high-CTR video thumbnails."},
                    {"name": "Presentations, Pitch Decks & Company Profiles", "description": "Investor pitch decks (5–25+ slides) and basic-to-advanced company profile designs."},
                    {"name": "Infographics & Data Visualization", "description": "Custom visual translation of complex data and educational content."},
                    {"name": "Custom Icon Sets & Digital Assets", "description": "Bespoke iconography, email visual templates, and reusable social post/story templates."},
                    {"name": "Packaging Design", "description": "Print-ready retail and e-commerce product packaging design."},
                    {"name": "3D Product Animation & CGI Faux-OOH Visuals", "description": "Hyper-realistic 3D product renders and viral CGI mixed-reality Reels."},
                    {"name": "Interactive UI Motion Design Systems", "description": "Lightweight Lottie and Rive micro-animations for web and mobile interfaces."},
                ],
            },
            {
                "code": "4.3",
                "name": "Print, Offline & Traditional Marketing",
                "services": [
                    {"name": "Hoarding & Billboard Design", "description": "Large-format outdoor advertising layouts."},
                    {"name": "Pamphlet Marketing & Newspaper Ads", "description": "Print media advertisements and local distribution flyers."},
                    {"name": "Print Brochures & Visiting Card Design", "description": "Physical corporate stationery and print/digital brochures."},
                    {"name": "Event Branding", "description": "Physical booth, stage, and experiential event collateral."},
                ],
            },
            {
                "code": "4.4",
                "name": "Organic Social Media Management (SMM) & Owned Communities",
                "services": [
                    {"name": "Multi-Platform Channel Management", "description": "End-to-end organic management across Instagram, Facebook, LinkedIn, X (Twitter), YouTube, Pinterest, Snapchat, and Threads."},
                    {"name": "Profile Overhaul & Aesthetic Grid Planning", "description": "Complete profile setup, bio/CTA/highlights optimization, and visual feed alignment."},
                    {"name": "Content Calendars, Daily Scheduling & Algorithm Optimization", "description": "Monthly publishing (12–45+ posts, 4–30+ Reels, 10–45+ Stories) with platform algorithm alignment."},
                    {"name": "Hashtag Strategy & Viral Trend Execution", "description": "Advanced hashtag research, viral content strategy, and trend execution."},
                    {"name": "Active Community Management", "description": "Audience interaction, comment/DM engagement, and organic follower growth optimization."},
                    {"name": "Organic Social Media Analytics & Reporting", "description": "Daily, weekly, and monthly transparent organic reach and engagement reporting."},
                    {"name": "Owned Community Architecture & Moderation", "description": "Building and moderating branded retention communities across WhatsApp Communities, Discord, Telegram, and Circle/Skool."},
                ],
            },
            {
                "code": "4.5",
                "name": "Traditional SEO, Generative Engine Optimization (GEO) & Programmatic SEO",
                "services": [
                    {"name": "On-Page, Technical, Off-Page & YouTube SEO", "description": "Keyword integration, site architecture, crawlability, backlink authority, and YouTube channel/video search optimization."},
                    {"name": "Local SEO & Google Business Profile Optimization", "description": "Local search ranking and Google Business Profile optimization."},
                    {"name": "Generative Engine Optimization (GEO) & Answer Engine Optimization (AEO)", "description": "Entity structuring, citation engineering, and conversational schema so client brands rank inside ChatGPT, Perplexity, Gemini, and Google AI Overviews."},
                    {"name": "Programmatic SEO (pSEO) at Scale", "description": "Database-driven generation of hundreds of localized or comparison landing pages to capture long-tail search intent."},
                ],
            },
            {
                "code": "4.6",
                "name": "Content Writing, Editorial Authority & Executive Personal Branding",
                "services": [
                    {"name": "SEO Blog & Enterprise Article Writing", "description": "Research-backed blog posts (2–20/month), deep keyword research, topical authority strategy, and content clusters."},
                    {"name": "Website, SEO Landing Page & Product Copywriting", "description": "Core website page copy, organic SEO landing page copy, brand narratives, and product/service descriptions."},
                    {"name": "Social Media Captions & Hook Engineering", "description": "Platform-optimized captions (20–80/month) with viral hooks, storytelling structures, and CTAs."},
                    {"name": "Video & Podcast Scriptwriting", "description": "Short-form scripts (Reels/Shorts), long-form YouTube scripts, and podcast/interview scripts."},
                    {"name": "Personal Branding & LinkedIn Authority Content", "description": "Strategic personal brand positioning and authority-building LinkedIn content for founders and professionals."},
                    {"name": "Executive Ghostwriting Engine & Podcast Guest PR Tours", "description": "Interview-driven multi-channel CXO thesis development, comment-network orchestration, and booking founders as guests on top industry podcasts."},
                ],
            },
            {
                "code": "4.7",
                "name": "Video Production, On-Location Shooting, AI Avatar Studio & Localization",
                "services": [
                    {"name": "On-Location & Studio Video Shooting", "description": "Single- and multi-location professional video shoots, creative direction, shot planning, and raw footage management."},
                    {"name": "Reel & Short-Form Video Production", "description": "End-to-end Reel and YouTube Shorts creation, editing, and short-form video strategy."},
                    {"name": "Promotional Videos & Commercial Ads", "description": "High-impact promotional videos, commercial ads, and overarching video strategy."},
                    {"name": "Motion Graphics, Video Editing, Subtitles & VFX", "description": "Animated motion graphics, retention-engineered captions, cinematic transitions, and VFX."},
                    {"name": "Podcast Editing", "description": "Audio and video post-production for podcasts."},
                    {"name": "AI Avatar Studio & Founder Digital Twins", "description": "Photorealistic AI video avatars and cloned voice models enabling founders to scale daily video content without filming."},
                    {"name": "Automated Vernacular Video Dubbing & Lip-Sync", "description": "Translating and lip-syncing master videos into 10+ Indian and international languages for regional market penetration."},
                ],
            },
            {
                "code": "4.8",
                "name": "Influencer Marketing, UGC Factory, Live Commerce & ORM",
                "services": [
                    {"name": "Influencer Collaborations & Creator Partnerships", "description": "Vetting creators, managing brand promotions, product campaigns, and result-driven outreach."},
                    {"name": "Scalable UGC (User-Generated Content) Ad Factory", "description": "Managing a roster of everyday creators to produce authentic unboxing, testimonial, and problem-solution videos."},
                    {"name": "Live Commerce & Shoppable Video Production", "description": "Scripting, studio setup, and technical streaming for live shopping events on Instagram, YouTube, and Amazon Live."},
                    {"name": "Online Reputation Management (ORM) & Review Engineering", "description": "Sentiment monitoring, crisis suppression, and systematic positive review generation across Google Business Profile, Trustpilot, Glassdoor, and AmbitionBox."},
                ],
            },
        ],
    },
]


def get_catalog_summary() -> Dict[str, Any]:
    total_categories = sum(len(d["categories"]) for d in CANVASA_DIVISIONS)
    total_services = sum(len(cat["services"]) for d in CANVASA_DIVISIONS for cat in d["categories"])
    return {
        "total_divisions": len(CANVASA_DIVISIONS),
        "total_categories": total_categories,
        "total_services": total_services,
        "divisions": CANVASA_DIVISIONS,
    }


def recommend_canvasa_services(
    *,
    industry: str = "",
    requirements: str = "",
    raw_site: Optional[Dict[str, Any]] = None,
    challenges: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Evidence-based recommendation engine mapping prospect signals & business needs to CANVASA services."""
    recs: List[Dict[str, Any]] = []
    seen = set()

    def add_rec(division: str, code: str, service: str, priority: str, rationale: str):
        key = (code, service)
        if key in seen:
            return
        seen.add(key)
        recs.append(
            {
                "division": division,
                "category_code": code,
                "service_name": service,
                "priority": priority,
                "rationale": rationale,
            }
        )

    site = raw_site or {}
    techs = [t.lower() for t in site.get("detected_technologies", [])]
    text_blob = f"{industry} {requirements} {' '.join(challenges or [])}".lower()

    # 1. Website & Technical Signals -> Division 2 & Division 4
    if site and site.get("verification_status") == "verified_live_http":
        if not site.get("https_enabled"):
            add_rec(
                "Web & App Development",
                "2.6",
                "Advanced Cybersecurity & Data Protection",
                "high",
                "Primary website does not enforce HTTPS; SSL hardening and security remediation recommended.",
            )
        if not site.get("has_mobile_viewport"):
            add_rec(
                "Web & App Development",
                "2.4",
                "Responsive Cross-Device Design",
                "high",
                "Missing mobile viewport tag detected; responsive UI/UX upgrade will recover mobile conversions.",
            )
        if not site.get("has_structured_data") or not site.get("has_canonical") or site.get("meta_description_length", 0) < 70:
            add_rec(
                "Branding & Digital Marketing",
                "4.5",
                "Generative Engine Optimization (GEO) & Answer Engine Optimization (AEO)",
                "high",
                "Missing Schema.org structured data or core SEO meta tags; Technical SEO + GEO/AEO will improve Google & AI search visibility.",
            )
        if not any(t in techs for t in ["hubspot", "google analytics / gtm"]):
            add_rec(
                "Performance & Growth Marketing",
                "3.3",
                "Server-Side Tracking & Signal Recovery",
                "high",
                "No major analytics/conversion tag detected on homepage; pixel + server-side GTM/CAPI setup enables measurable ROI.",
            )
        if "shopify" in techs:
            add_rec(
                "Performance & Growth Marketing",
                "3.2",
                "Shopify Marketing",
                "high",
                "Shopify storefront detected; dedicated Shopify paid + retention growth scaling is directly applicable.",
            )
            add_rec(
                "AI Automations",
                "1.1",
                "E-Commerce COD Verification & NDR Resolution Bots",
                "medium",
                "E-commerce storefront can reduce RTO losses via automated WhatsApp/Voice COD verification.",
            )
        if "wordpress" in techs:
            add_rec(
                "Web & App Development",
                "2.6",
                "Website Speed & Performance Optimization",
                "medium",
                "WordPress CMS detected; Core Web Vitals and server performance tuning can accelerate page loads and SEO.",
            )

    # 2. Keyword & Business Requirement Signals across all 4 CANVASA Divisions
    if any(k in text_blob for k in ["ai", "automat", "chatbot", "voice", "support", "rag", "workflow", "crm", "erp", "tally", "invoice", "hr", "whatsapp bot"]):
        add_rec(
            "AI Automations",
            "1.1",
            "Conversational AI, Vernacular Voice Agents & AI Chatbots",
            "high",
            "Business requirements indicate high ROI from 24/7 AI chatbots, customer support automation, or vernacular voice callers.",
        )
        add_rec(
            "AI Automations",
            "1.3",
            "Business Workflow & CRM Pipeline Automation",
            "high",
            "Eliminate manual operational bottlenecks with webhook/API automation across CRM, finance (IDP), and internal workflows.",
        )

    if any(k in text_blob for k in ["ecommerce", "e-commerce", "d2c", "retail", "store", "shop", "shopify", "amazon", "blinkit", "zepto", "ondc"]):
        add_rec(
            "Web & App Development",
            "2.3",
            "Custom E-Commerce, Shopify & WhatsApp Commerce",
            "high",
            "Commerce-focused business model benefits from composable storefronts, WhatsApp in-chat checkout, and ONDC integration.",
        )
        add_rec(
            "Performance & Growth Marketing",
            "3.2",
            "E-Commerce, Quick-Commerce & Marketplace Performance",
            "high",
            "Scale product visibility and ROAS across Shopify, Amazon, and Q-Commerce (Blinkit/Zepto/Instamart).",
        )

    if any(k in text_blob for k in ["app", "mobile", "android", "ios", "flutter", "pwa", "saas", "mvp", "portal", "booking", "real estate", "restaurant", "fitness"]):
        add_rec(
            "Web & App Development",
            "2.1",
            "Flutter / Native Mobile App & Vertical App Engineering",
            "high",
            "Strong fit for CANVASA's cross-platform mobile apps, offline-first PWAs, or industry-specific vertical portals.",
        )

    if any(k in text_blob for k in ["lead", "outbound", "b2b", "pipeline", "sales", "ads", "ppc", "meta", "google ads", "linkedin", "conversion", "cro", "funnel", "growth"]):
        add_rec(
            "Performance & Growth Marketing",
            "3.5",
            "Programmatic B2B Prospecting & Cold Outbound Infrastructure (RevOps)",
            "high",
            "Accelerate qualified B2B pipeline with enriched ABM workflows, SPF/DKIM/DMARC deliverability engineering, and multi-channel outbound.",
        )
        add_rec(
            "Performance & Growth Marketing",
            "3.1",
            "Paid Media, PPC & LinkedIn/Google/Meta Ads",
            "medium",
            "Capture high-intent demand with targeted search, LinkedIn B2B, and retargeting campaigns.",
        )

    if any(k in text_blob for k in ["brand", "logo", "design", "social", "smm", "video", "reel", "seo", "content", "influencer", "ugc", "reputation", "linkedin", "founder"]):
        add_rec(
            "Branding & Digital Marketing",
            "4.5",
            "Traditional SEO, GEO & Programmatic SEO (pSEO)",
            "high",
            "Build compounding organic authority across Google Search and AI answer engines (ChatGPT, Gemini, Perplexity).",
        )
        add_rec(
            "Branding & Digital Marketing",
            "4.6",
            "Executive Personal Branding & LinkedIn Authority Content",
            "medium",
            "Position leadership as category authorities via research-backed content, LinkedIn thought leadership, and video/AI avatar production.",
        )

    # 3. Guarantee balanced multi-division recommendations if sparse input
    if len(recs) < 3:
        add_rec(
            "AI Automations",
            "1.3",
            "Automated Lead Generation & CRM Pipeline Automation",
            "high",
            "Streamline lead capture, qualification scoring, and CRM lifecycle triggers to increase sales conversion velocity.",
        )
        add_rec(
            "Performance & Growth Marketing",
            "3.3",
            "Conversion Rate Optimization (CRO) & Tracking Infrastructure",
            "high",
            "Optimize landing page conversion rates and establish server-side attribution for measurable growth ROI.",
        )
        add_rec(
            "Branding & Digital Marketing",
            "4.5",
            "Technical SEO & Generative Engine Optimization (GEO/AEO)",
            "medium",
            "Strengthen organic discovery across both traditional search engines and AI-powered discovery platforms.",
        )
        add_rec(
            "Web & App Development",
            "2.2",
            "SEO-Friendly Web Architecture & Conversion Landing Pages",
            "medium",
            "Ensure fast, crawlable, mobile-optimized web architecture built to convert B2B visitors into demos.",
        )

    return recs[:6]
