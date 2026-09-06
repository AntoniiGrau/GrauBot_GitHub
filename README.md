# AI-Powered WhatsApp Chatbot for Restaurants
A production-ready, **Serverless backend architecture** built with **Python** and deployed on **AWS Lambda**. 
This chatbot automates customer interactions for a restaurant, handling instant menu routing, fixed business rules
(such as location, hours, and banking payments via Nequi/Daviplata), and leverages the **OpenAI API (GPT-4o-mini)** 
to handle open-ended customer inquiries dynamically.

## Architecture Overview
The system operates via an event-driven flow:
1. **Meta Webhook Validation:** Validates secure verification challenges (hub.challenge) sent by Meta developers portal.
2. **Payload Processing:** Safely decodes Base64 web requests, normalizes string criteria, and extracts user variables (phone number, dynamic strings, or attachment data).
3. **Conditional Rule Execution:** Filters precise matching phrases (e.g., menu demands, hours, payment preferences) to minimize token consumption.
4. **AI Fallback Guard:** If structural patterns fail, the state rolls over to gpt-4o-mini leveraging systemic rules to craft human-centric assistant answers.

## Environment Variables Configuration
To run this project securely on AWS Lambda or local simulations, ensure the following environment variables are properly mounted:
Variable  Description 
`OPENAI_API_KEY` Credentials to consume OpenAI models. 
`WHATSAPP_TOKEN` Bearer Access Token authorized via Meta Developer Dashboard. 
`WHATSAPP_PHONE_NUMBER_ID` Digital identifier for your business contact line. 
`META_VERIFY_TOKEN` Custom matching phrase chosen to authenticate your secure Webhook. 

