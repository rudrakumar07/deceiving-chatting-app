"""
Sample newspaper articles for the public facade.
These are hardcoded to keep things simple — no database table needed.
"""

ARTICLES = [
    {
        "id": "1",
        "title": "Global Markets Rally Amid Economic Optimism",
        "subtitle": "Investors respond to positive employment data across major economies",
        "author": "Sarah Mitchell",
        "date": "2026-02-18",
        "category": "Business",
        "summary": "Stock markets around the world surged to new highs as employment figures exceeded expectations in several major economies.",
        "content": (
            "Stock markets around the world surged to new highs as employment"
            " figures exceeded expectations in several major economies. The S&P"
            " 500 gained 2.3% while European indices followed suit with similar"
            " advances.\n\n"
            "Analysts attribute the rally to a combination of strong corporate"
            " earnings and easing inflation concerns. Central banks have signaled"
            " a cautious approach to monetary policy, which has further boosted"
            " investor confidence.\n\n"
            "\"We're seeing a broad-based recovery that suggests sustained growth"
            " ahead,\" said Maria Chen, chief economist at Global Financial"
            " Advisors. \"The labor market data is particularly encouraging.\""
        ),
    },
    {
        "id": "2",
        "title": "Breakthrough in Quantum Computing Announced",
        "subtitle": "Research team achieves stable qubit operation at room temperature",
        "author": "David Park",
        "date": "2026-02-17",
        "category": "Technology",
        "summary": "Scientists at the Institute for Advanced Computing have demonstrated a quantum processor that operates reliably at room temperature.",
        "content": (
            "Scientists at the Institute for Advanced Computing have demonstrated"
            " a quantum processor that operates reliably at room temperature,"
            " eliminating the need for expensive cooling systems that have"
            " limited practical quantum computing applications.\n\n"
            "The breakthrough uses a novel approach to qubit isolation that"
            " reduces decoherence by three orders of magnitude compared to"
            " previous methods. This could accelerate the development of"
            " practical quantum computers by years.\n\n"
            "\"This changes the economics of quantum computing entirely,\" said"
            " lead researcher Dr. James Liu. \"We can now envision quantum"
            " processors in standard server rooms rather than specialized"
            " cryogenic facilities.\""
        ),
    },
    {
        "id": "3",
        "title": "Mediterranean Diet Linked to Improved Cognitive Health",
        "subtitle": "Long-term study of 15,000 participants reveals significant benefits",
        "author": "Elena Rodriguez",
        "date": "2026-02-16",
        "category": "Health",
        "summary": "A comprehensive 20-year study has found that adherence to a Mediterranean diet significantly reduces the risk of cognitive decline.",
        "content": (
            "A comprehensive 20-year study published in The Lancet has found"
            " that strict adherence to a Mediterranean diet reduces the risk"
            " of cognitive decline by up to 35% in adults over 50.\n\n"
            "The study tracked 15,000 participants across eight countries,"
            " making it the largest investigation into diet and brain health"
            " ever conducted. Researchers controlled for exercise, genetics,"
            " and socioeconomic factors.\n\n"
            "\"The results are compelling,\" said Dr. Anna Petrov, the study's"
            " principal investigator. \"The combination of healthy fats from"
            " olive oil and fish, along with antioxidant-rich vegetables,"
            " appears to have a protective effect on neural pathways.\""
        ),
    },
    {
        "id": "4",
        "title": "International Climate Summit Reaches Historic Agreement",
        "subtitle": "195 nations commit to accelerated emission reduction targets",
        "author": "Michael Torres",
        "date": "2026-02-15",
        "category": "World",
        "summary": "World leaders have signed a landmark agreement to reduce carbon emissions by 60% by 2035, surpassing previous commitments.",
        "content": (
            "World leaders gathered in Geneva have signed a landmark agreement"
            " to reduce carbon emissions by 60% by 2035, significantly"
            " surpassing the targets set in previous climate accords.\n\n"
            "The agreement includes binding provisions for developed nations"
            " to fund green energy transitions in developing countries, with"
            " a total commitment of $500 billion over the next decade.\n\n"
            "\"This is the kind of decisive action the planet needs,\" said"
            " UN Secretary-General's special envoy for climate. \"For the first"
            " time, we have both the political will and the financial mechanisms"
            " to make real change.\""
        ),
    },
    {
        "id": "5",
        "title": "City Marathon Breaks Participation Record",
        "subtitle": "Over 85,000 runners take to the streets in annual event",
        "author": "Jessica Adams",
        "date": "2026-02-14",
        "category": "Sports",
        "summary": "The annual city marathon attracted a record 85,000 participants, with runners from 92 countries competing across all categories.",
        "content": (
            "The annual city marathon attracted a record 85,000 participants"
            " this weekend, with runners from 92 countries competing across"
            " all categories from elite to recreational.\n\n"
            "Ethiopian runner Bekele Tadesse took the men's title with a time"
            " of 2:01:45, while Kenya's Priscah Jeptoo won the women's race"
            " in 2:17:32. Both times rank among the fastest ever recorded on"
            " the course.\n\n"
            "\"The growth of this event reflects the global running boom,\" said"
            " race director Thomas Müller. \"We had to close registration three"
            " months early for the first time in the event's 40-year history.\""
        ),
    },
    {
        "id": "6",
        "title": "New Space Telescope Captures First Images of Exoplanet Atmosphere",
        "subtitle": "Webb successor reveals chemical composition of distant world",
        "author": "Robert Chang",
        "date": "2026-02-13",
        "category": "Science",
        "summary": "The recently launched Horizon Space Telescope has returned its first detailed analysis of an exoplanet's atmosphere, detecting signs of water vapor.",
        "content": (
            "The recently launched Horizon Space Telescope has returned its"
            " first detailed spectroscopic analysis of an exoplanet's"
            " atmosphere, detecting clear signatures of water vapor, methane,"
            " and carbon dioxide on a world 120 light-years away.\n\n"
            "The planet, designated HST-1b, orbits within the habitable zone"
            " of a sun-like star, making it one of the most promising"
            " candidates for potential habitability ever identified.\n\n"
            "\"These are exactly the chemical signatures we would hope to find"
            " on a world capable of supporting life,\" said project scientist"
            " Dr. Lisa Yamamoto. \"While this doesn't prove life exists there,"
            " it narrows our search considerably.\""
        ),
    },
    {
        "id": "7",
        "title": "Renowned Museum Unveils Restored Renaissance Masterpiece",
        "subtitle": "Five-year restoration reveals hidden details in 16th-century painting",
        "author": "Catherine Bell",
        "date": "2026-02-12",
        "category": "Culture",
        "summary": "After five years of painstaking restoration, a major Renaissance painting has been unveiled with previously hidden details now visible.",
        "content": (
            "After five years of meticulous restoration work, the National"
            " Gallery has unveiled a major Renaissance painting with stunning"
            " details that had been obscured by centuries of varnish and"
            " previous restoration attempts.\n\n"
            "Advanced imaging techniques revealed an entire figure that had"
            " been painted over in the 18th century, along with intricate"
            " background details that fundamentally change art historians'"
            " understanding of the work.\n\n"
            "\"It's like seeing this painting for the first time in 400 years,\""
            " said chief conservator Dr. Paolo Martini. \"The colors, the"
            " detail — it's a revelation that will rewrite several chapters of"
            " Renaissance art history.\""
        ),
    },
]
