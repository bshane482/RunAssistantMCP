# RunAssistantMCP

An AI-powered **walking & running route assistant** that generates routes, estimates runtime, and provides real-time weather using Google Maps, Weather APIs, and Gemini.

![RunAssistantMCP Home Page](reference/HomePage.png)

## Features

- **Route Generation**: Create walking routes (loop, out-and-back, or multi-point)
- **Direct Routing**: Generate routes between multiple locations
- **Weather Integration**: Get real-time weather for any route
- **Runtime Estimation**: Calculate run duration based on pace
- **AI Agent**: Gemini-powered assistant with tool-calling (LangGraph + MCP)
- **Interactive UI**: Built with Chainlit
- **Cloud Deployment**: Docker + Google Cloud Run support

## Setup Instructions

### Prerequisites

- Python 3.12
- Google Cloud account
- Google Maps API key
- WeatherAPI key
- Gemini API key

## 1. Server Setup (MCP Backend)

```
cd server

python3 -m venv env
source env/bin/activate
pip install -r requirements.txt

python3 server.py
```

## 2. Client Setup (UI + Agent)

```
cd client

python3 -m venv env
source env/bin/activate
pip install -r requirements.txt

chainlit run client.py -w
```

## 3. Environment Variables

Create a `.env` file in the project root directory:
```
GOOGLE_MAPS_API_KEY=your_maps_key
WEATHER_API_KEY=your_weather_key
GEMINI_API_KEY=your_gemini_key
```

## Getting API Keys

### Google Maps API
1. Go to: [https://console.cloud.google.com/](https://console.cloud.google.com/)
2. Create a project
3. Enable the following APIs:
   - Directions API
   - Geocoding API
   - Places API
4. Go to APIs & Services → Credentials
5. Click Create API Key

**Important:**
- Billing must be enabled for Maps APIs

### Weather API
1. Go to [https://www.weatherapi.com/](https://www.weatherapi.com/)
2. Sign up for a free account
3. Copy your API key

### Gemini API
1. Go to Google AI Studio: [https://aistudio.google.com/](https://aistudio.google.com/)
2. Generate an API key
3. Add it to your `.env`

## Running Locally

**Start server:**
```
cd server
python3 server.py
```

**Start client:**
```
cd client
chainlit run client.py -w
```

**Open in browser:**
[http://localhost:8000](http://localhost:8000)

## Usage

Example queries:
- "What's the weather in Portland, Oregon?"
- "Can you generate a route from Portland State University to the Moda Center in Portland? What is the total distance of this route?"
- "Give me a 3-mile loop starting at Portland State University, how long would this take me if I run at a pace of 8 minutes per mile?"
- Reference images can be found in the `reference` folder to see example outputs

## Docker + Google Cloud Deployment

### 1. Build Docker Image
```
gcloud builds submit --tag gcr.io/<PROJECT_ID>/RunAssistant
```

### 2. Deploy to Cloud Run
```
gcloud run deploy RunAssistant \
  --image gcr.io/<PROJECT_ID>/RunAssistant \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_MAPS_API_KEY=<MAPS_KEY>,WEATHER_API_KEY=<WEATHER_KEY>,GEMINI_API_KEY=<GEMINI_KEY>
```

### 3. Cleanup
```
gcloud run services delete RunAssistant --region us-central1

gcloud container images delete gcr.io/<PROJECT_ID>/RunAssistant
```

## Project Structure
```
├── .env
├── client
│   ├── client.py
│   ├── requirements.txt
│   └── chainlit.md
└── server
    ├── server.py
    ├── Dockerfile
    ├── requirements.txt
    └── tools
        ├── maps_tool.py
        ├── weather_tool.py
        └── utils.py
```

## API / MCP Tools

The MCP server exposes the following tools:

- `generate_running_route` - Create loop or out-and-back routes
- `direct_route` - Multi-location routing
- `google_maps_link` - Build a clickable Google Maps directions URL
- `weather_for_place` - Weather by location
- `weather_for_coords` - Weather by coordinates
- `runtime_estimate` - Calculate run duration

## Technologies Used
- **Frontend/UI**: Chainlit
- **Backend**: FastMCP
- **AI**: Google Gemini (LangChain)
- **Agent Framework**: LangGraph
- **Maps**: Google Maps API
- **Weather**: WeatherAPI
- **Deployment**: Docker, Google Cloud Run

## Notes
- All routes are walking mode only (enforced by agent rules)
- No manual estimation - all data comes from APIs
- Turn-by-turn directions are always included
