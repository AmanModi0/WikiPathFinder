# 🌐 WikiPathFinder

Have you ever played the **Wikipedia Game**, trying to click your way from "Cat" to "Apollo 11" using only the blue links in the text? 

**WikiPathFinder** is an ultra-fast, intelligent command-line tool that finds the shortest path between any two Wikipedia articles. It can scan tens of thousands of pages in seconds to find the exact sequence of links you need.

---

## 🚀 Getting Started

### Installation
1. Clone the repository and navigate to the directory:
   ```bash
   git clone https://github.com/yourusername/wikipathfinder.git
   cd wikipathfinder
   ```
2. Set up a virtual environment and install requirements:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

### Usage
Run the script by providing a starting article and a target article:
```bash
python -m wikipathfinder --start "World Cup" --end "Cup Noodles"
```

**Optional Flags:**
- `--max-depth`: Limit how many clicks deep the search can go (default: 6).
- `--no-cache`: Force the bot to ignore the local database and fetch fresh data from Wikipedia.

---

## 🧠 How It Works (The Strategy)

Finding the shortest path across 6.5 million Wikipedia articles is incredibly difficult. If you just clicked randomly, you'd be searching forever. WikiPathFinder uses three advanced strategies to solve this problem in seconds.

### 1. Bidirectional Breadth-First Search (BFS)
Instead of just starting at the beginning and blindly searching forward, WikiPathFinder searches **from both ends simultaneously**. 

Imagine digging a tunnel through a mountain. Instead of one team digging all the way through, you put a team on both sides of the mountain and have them dig towards each other until they meet in the middle. 

```mermaid
graph LR
    classDef startEnd fill:#f9f,stroke:#333,stroke-width:2px;
    classDef node fill:#bbf,stroke:#333,stroke-width:1px;
    classDef intersect fill:#bfb,stroke:#333,stroke-width:2px;

    Start((Start Node)):::startEnd
    End((Target Node)):::startEnd
    
    A1((Forward 1)):::node
    A2((Forward 2)):::node
    
    B1((Backward 1)):::node
    B2((Backward 2)):::node

    Intersection((Intersection!)):::intersect

    Start -->|outlink| A1
    Start -->|outlink| A2
    
    A1 -->|outlink| Intersection
    
    B1 -->|inlink| Intersection
    B2 -->|inlink| Intersection
    
    End -->|inlink| B1
    End -->|inlink| B2
```

By intelligently picking whichever side has fewer links to explore at any given moment, the algorithm avoids getting bogged down in massive pages (like "United States") and drastically reduces the total number of pages it needs to check.

### 2. Extreme Concurrency & Early Termination
When the bot needs to explore 500 links, it doesn't check them one by one. It uses asynchronous programming to send out up to **50 parallel requests** to Wikipedia at the exact same time.

But it gets even smarter: it actively monitors every single concurrent request the millisecond it returns. As soon as *one* of those requests finds the connecting link, the bot immediately **cancels all remaining background requests**. This "early termination" bypasses the need to wait for thousands of other pages to finish downloading, slashing the search time by over 80%.

### 3. RAM-First Caching
Downloading thousands of Wikipedia pages takes a toll on the network. WikiPathFinder features a 2-tier caching system:
- **RAM Cache:** During the frantic, high-speed search, the bot saves links exclusively to lightning-fast RAM memory so it never has to wait for disk I/O operations.
- **SQLite Database:** At the end of every round, the bot takes everything in the RAM cache and flushes it to a local SQLite database (`wiki_cache.db`). 

The next time you search for a path that overlaps with previously searched pages, the bot will pull the links from your hard drive instantly instead of asking Wikipedia!

---

## 📊 Performance Example

Because of these optimizations, even incredibly deep paths can be found almost instantly.

```text
Finding path from 'Interwoven' to 'Bodh Stupa'...
Round 1: Forward frontier size: 1, Backward frontier size: 1
Round 2: Forward frontier size: 6, Backward frontier size: 1
Round 3: Forward frontier size: 6, Backward frontier size: 13
Round 4: Forward frontier size: 593, Backward frontier size: 13
Round 5: Forward frontier size: 593, Backward frontier size: 4248

--- Success! ---
Clicks: 5
Path: Interwoven -> Mo'Nique -> Barbara Hershey -> Shaolin Monastery -> Buddhist pilgrimage sites -> Bodh Stupa
Pages explored: 5475
Time taken: 8.46 seconds
```
