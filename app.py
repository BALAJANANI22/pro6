import streamlit as st
import pandas as pd
import re
from duckduckgo_search import DDGS
import time # Import time for simulation
# Removed joblib and nltk imports as model and complex NLP are no longer needed

# --- Data Loading and Preparation (Trusted Sources) ---
try:
    df_news = pd.read_csv('news.csv')
    trusted_urls = df_news['url'].tolist()
    # Clean up trusted URLs - remove comments and whitespace and ensure domain format
    trusted_domains = []
    for url in trusted_urls:
        if isinstance(url, str):
            cleaned_url = url.split('#')[0].strip()
            try:
                # Extract domain from URL
                domain_match = re.search(r'https?://(?:www\.)?([^/]+)', cleaned_url)
                if domain_match:
                    trusted_domains.append(domain_match.group(1))
            except Exception as e:
                # print(f"Could not extract domain from {cleaned_url}: {e}") # Optional: for debugging
                continue # Skip if domain extraction fails

    # Use a set for faster lookup
    trusted_domains_set = set(trusted_domains)
    # print(f"Loaded {len(trusted_domains_set)} trusted domains.") # Optional: for debugging)

except FileNotFoundError:
    st.error("Error: news.csv not found. Please make sure the file is in the same directory.")
    trusted_domains_set = set()
except Exception as e:
    st.error(f"Error loading trusted news sources: {e}")
    trusted_domains_set = set()


# --- Streamlit App Structure and Frontend Design ---
st.markdown(
    """
    <style>
    .reportview-container {
        background: linear-gradient(to right, #f63366, #ffb3ba); /* Gradient background */
        color: white; /* Default text color */
    }
    .sidebar .sidebar-content {
        background: linear-gradient(to right, #f63366, #ffb3ba); /* Gradient background for sidebar */
    }
    h1 {
        color: white; /* Title color */
        text-align: center;
        animation: fadeIn 2s ease-in-out; /* Simple fade-in animation */
    }
    @keyframes fadeIn {
        0% { opacity: 0; }
        100% { opacity: 1; }
    }
     .stTextArea textarea {
        background-color: #ffebee; /* Light pink background for text area */
        color: #424242; /* Darker text color */
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.title('News Credibility Checker')
st.write('Enter a news article below to check its credibility by searching for its content on trusted news websites.')

# --- User Input ---
article_text = st.text_area("Paste the news article here:")

# --- Analysis Trigger ---
if st.button("Check Credibility"):
    if not article_text:
        st.warning("Please enter some text to analyze.")
    elif not trusted_domains_set:
        st.error("Trusted news sources not loaded. Cannot perform credibility check.")
    else:
        st.write("Searching trusted sources...")

        # --- Content Search and Cross-checking ---
        # Use the first few sentences as the search query to keep it concise
        # Also try including the article title if available, although not explicitly in this flow
        # Let's refine the query to be more specific and include quotes
        search_query = f'"{". ".join(article_text.split(". ")[:2])}" site:' + ' site:'.join(list(trusted_domains_set)[:5]) # Search quoted first two sentences on up to 5 trusted sites

        if len(search_query) > 300: # Limit query length
            search_query = search_query[:300] + "..."

        st.write(f"Searching online for: **'{search_query}'**")

        found_on_trusted_site = False
        search_results_list = [] # To display relevant search results

        with DDGS() as ddgs:
            try:
                # Add a delay to avoid hitting API limits
                time.sleep(1)
                # Search using the refined query
                results = ddgs.text(search_query, max_results=15) # Increased max_results again

                # Print raw search results for debugging
                print("\n--- Raw Search Results (for debugging) ---")
                for i, r in enumerate(results):
                    print(f"Result {i+1}: {r}")
                print("------------------------------------------\n")


                for r in results:
                     # Safely access 'link' and 'title' keys
                     result_link = r.get('url')
                     result_title = r.get('title', 'No title available') # Provide default if title is missing

                     if result_link: # Proceed only if link is available
                         try:
                             # Extract domain from search result URL
                             result_domain_match = re.search(r'https?://(?:www\.)?([^/]+)', result_link)
                             if result_domain_match:
                                 result_domain = result_domain_match.group(1)
                                 # Check if the search result domain is in our set of trusted domains
                                 # Use a more flexible check - check if any part of trusted domain is in result domain
                                 if any(td in result_domain for td in trusted_domains_set):
                                     found_on_trusted_site = True
                                     search_results_list.append(f"- [{result_title}]({result_link})") # Store trusted results
                                     # We can stop searching once one trusted source is found, or continue to show all
                                     # break # Uncomment this line to stop after finding the first trusted source

                         except Exception as e:
                             # print(f"Could not process search result URL {result_link}: {e}") # Optional: for debugging
                             continue # Skip if domain extraction fails
                     else:
                          # print(f"Skipping search result due to missing link: {r}") # Optional: for debugging
                          continue # Skip this result if link is missing


            except Exception as e:
                st.error(f"An error occurred during online search: {e}")


        # --- Display Results ---
        st.write("## Credibility Assessment:")

        if found_on_trusted_site:
            st.success("✅ Based on searching, similar content was found on one or more trusted news websites.")
            if search_results_list:
                 st.write("Matching results found on trusted sites:")
                 for item in search_results_list:
                     st.markdown(item)
        else:
            st.warning("⚠️ Based on searching, similar content was **not** found on trusted news websites.")
            st.info("This does not definitively prove the article is fake, but suggests caution and further investigation.")


        # User feedback section
        st.write("---") # Add a separator
        st.write("Provide Feedback:")
        feedback = st.text_area("Tell us what you think about the result:", key="feedback_area") # Added a key
        if st.button("Submit Feedback", key="feedback_button"): # Added a key
            st.write("Thank you for your feedback!") # In a real app, you would store this feedback
