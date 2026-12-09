from alpha_beta_search import AlphaBetaSearcher

# Create the searcher (this loads the CSV files)
searcher = AlphaBetaSearcher()

# Search with some very common Docker words
results = searcher.search(["docker", "image", "container"], max_results=3, min_score=1.0)

print("Number of results:", len(results))
for score, section in results:
    print("Score:", score, "File:", section["file_path"], "Heading:", section["heading"])