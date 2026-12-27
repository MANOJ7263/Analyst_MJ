"""Built-in realistic sample datasets for Analyst_MJ."""

from __future__ import annotations

import io
import pandas as pd


def get_sample_csv(kind: str) -> tuple[bytes, str]:
    kind = kind.lower().strip()
    if kind == "movie":
        rows = [
            ("Inception", "Sci-Fi", "Christopher Nolan", 2010, 160000000, 836800000, 8.8, "United States", 148, "Mind-bending masterpiece with brilliant visuals and gripping story"),
            ("Interstellar", "Sci-Fi", "Christopher Nolan", 2014, 165000000, 731000000, 8.7, "United States", 169, "Emotional, breathtaking science fiction cinema and unforgettable score"),
            ("Parasite", "Thriller", "Bong Joon-ho", 2019, 11400000, 263000000, 8.5, "South Korea", 132, "Sharp, genius social thriller that keeps you hooked until the end"),
            ("RRR", "Action", "S. S. Rajamouli", 2022, 72000000, 160000000, 7.8, "India", 187, "Spectacular action epic with huge energy and emotional friendship"),
            ("Dangal", "Drama", "Nitesh Tiwari", 2016, 11000000, 340000000, 8.3, "India", 161, "Inspiring true story with outstanding performances and heart"),
            ("Dune: Part Two", "Sci-Fi", "Denis Villeneuve", 2024, 190000000, 714000000, 8.5, "United States", 166, "Stunning scale, incredible sound design, and triumphant storytelling"),
            ("Joker", "Drama", "Todd Phillips", 2019, 55000000, 1074000000, 8.4, "United States", 122, "Powerful dark character study with an unforgettable lead performance"),
            ("Oppenheimer", "Drama", "Christopher Nolan", 2023, 100000000, 975000000, 8.3, "United States", 180, "Intense historical thriller with exceptional acting and pacing"),
            ("The Dark Knight", "Action", "Christopher Nolan", 2008, 185000000, 1006000000, 9.0, "United States", 152, "Timeless superhero masterpiece with iconic villain and direction"),
            ("John Carter", "Sci-Fi", "Andrew Stanton", 2012, 263000000, 284000000, 6.6, "United States", 132, "Uneven pacing and bloated budget made it disappointing at the box office"),
            ("Cats", "Musical", "Tom Hooper", 2019, 95000000, 75000000, 2.8, "United Kingdom", 110, "Confusing, awful visual effects and weak story made it a terrible flop"),
            ("Morbius", "Action", "Daniel Espinosa", 2022, 75000000, 167000000, 5.1, "United States", 104, "Boring plot and weak script left audiences disappointed"),
            ("Everything Everywhere", "Sci-Fi", "Daniel Kwan", 2022, 25000000, 143000000, 7.8, "United States", 139, "Creative, hilarious, and surprisingly touching multiverse adventure"),
            ("Spirited Away", "Animation", "Hayao Miyazaki", 2001, 19000000, 395000000, 8.6, "Japan", 125, "Magical animated classic full of imagination and beauty"),
            ("Your Name", "Animation", "Makoto Shinkai", 2016, 4000000, 382000000, 8.4, "Japan", 106, "Gorgeous animation and deeply moving romantic fantasy"),
            ("Titanic", "Romance", "James Cameron", 1997, 200000000, 2264000000, 7.9, "United States", 194, "Epic timeless romance with monumental filmmaking achievement"),
            ("Avatar", "Sci-Fi", "James Cameron", 2009, 237000000, 2923000000, 7.9, "United States", 162, "Revolutionary visual spectacle and immersive world building"),
            ("KGF Chapter 2", "Action", "Prashanth Neel", 2022, 13000000, 155000000, 8.2, "India", 168, "Thrilling mass entertainer with bold cinematography and score"),
            ("The Flash", "Action", "Andy Muschietti", 2023, 200000000, 271000000, 6.7, "United States", 144, "Overloaded CGI and weak ending resulted in a disappointing loss"),
            ("Amelie", "Romance", "Jean-Pierre Jeunet", 2001, 10000000, 174000000, 8.3, "France", 122, "Charming, joyful, and visually delightful French classic"),
        ]
        df = pd.DataFrame(rows, columns=[
            "Movie Title", "Genre", "Director", "Release Year", "Budget",
            "Box Office Collection", "IMDb Rating", "Country", "Runtime (min)", "Review"
        ])
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        return buf.getvalue().encode("utf-8"), "Analyst_MJ_Movie_BoxOffice_Sample.csv"

    # Default: Product & Sales dataset with global regions & profitable + loss-making products
    rows = [
        ("2025-01-15", "MacBook Pro 14", "Electronics", "United States", "North America", 45, 89955, 63000),
        ("2025-01-22", "Noise Cancel Headphones", "Audio", "United Kingdom", "Europe", 120, 35880, 19200),
        ("2025-02-05", "Smart Watch Series 9", "Wearables", "India", "Asia", 180, 71820, 41400),
        ("2025-02-18", "Ergonomic Desk Chair", "Furniture", "Germany", "Europe", 65, 29250, 17550),
        ("2025-03-04", "4K Gaming Monitor", "Electronics", "Canada", "North America", 80, 39920, 27200),
        ("2025-03-19", "Legacy VR Headset", "Electronics", "United States", "North America", 30, 11700, 16800),
        ("2025-04-02", "Wireless Mechanical Keyboard", "Accessories", "Japan", "Asia", 210, 25200, 11550),
        ("2025-04-16", "Portable SSD 2TB", "Storage", "Australia", "Oceania", 140, 26600, 14700),
        ("2025-05-07", "Budget Tablet 8", "Electronics", "Brazil", "South America", 95, 14250, 17100),
        ("2025-05-21", "Studio Microphone", "Audio", "France", "Europe", 110, 21890, 11000),
        ("2025-06-03", "MacBook Pro 14", "Electronics", "India", "Asia", 52, 103948, 72800),
        ("2025-06-18", "Smart Home Hub", "Smart Home", "United States", "North America", 160, 19200, 22400),
        ("2025-07-09", "Standing Desk Pro", "Furniture", "United Kingdom", "Europe", 48, 33600, 19680),
        ("2025-07-24", "Bluetooth Speaker Mini", "Audio", "Germany", "Europe", 260, 23400, 11700),
        ("2025-08-11", "4K Gaming Monitor", "Electronics", "Japan", "Asia", 70, 34930, 23800),
        ("2025-08-26", "Noise Cancel Headphones", "Audio", "Canada", "North America", 145, 43355, 23200),
        ("2025-09-08", "Legacy VR Headset", "Electronics", "Mexico", "North America", 22, 8580, 12320),
        ("2025-09-22", "Smart Watch Series 9", "Wearables", "Singapore", "Asia", 130, 51870, 29900),
        ("2025-10-05", "Portable SSD 2TB", "Storage", "United States", "North America", 190, 36100, 19950),
        ("2025-10-19", "Ergonomic Desk Chair", "Furniture", "Australia", "Oceania", 55, 24750, 14850),
        ("2025-11-03", "Wireless Mechanical Keyboard", "Accessories", "France", "Europe", 240, 28800, 13200),
        ("2025-11-18", "MacBook Pro 14", "Electronics", "United Kingdom", "Europe", 60, 119940, 84000),
        ("2025-12-04", "Smart Watch Series 9", "Wearables", "United States", "North America", 215, 85785, 49450),
        ("2025-12-17", "Budget Tablet 8", "Electronics", "South Africa", "Africa", 80, 12000, 14400),
    ]
    df = pd.DataFrame(rows, columns=[
        "Order Date", "Product", "Category", "Country", "Region", "Quantity", "Revenue", "Cost"
    ])
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8"), "Analyst_MJ_Product_Sales_Sample.csv"
