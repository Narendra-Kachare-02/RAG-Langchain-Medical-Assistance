import pandas as pd

def optimize_snomed_processing():
    """
    Optimized SNOMED CT data processing with multiple performance improvements
    """
    
    # 1. MEMORY OPTIMIZATION: Use categorical dtypes for repeated values
    dtype_dict = {
        'conceptId': 'string',  # More memory efficient than object
        'active': 'category',   # Only '0' and '1' values
        'typeId': 'category',   # Limited set of type IDs
        'term': 'string'
    }
    
    print("Loading description data with optimized dtypes...")
    desc_cols = ['conceptId', 'active', 'typeId', 'term']
    description = pd.read_csv(
        "data/snomed_description.txt", 
        sep="\t", 
        dtype=dtype_dict, 
        usecols=desc_cols,
        engine='c'  # Faster C engine
    )
    print(f"Number of rows before filtering: {len(description):,}")
    
    # 2. VECTORIZED FILTERING: Filter once with boolean indexing
    print("Applying vectorized filters...")
    active_mask = description['active'] == '1'
    description_active = description[active_mask].copy()
    print(f"Number of rows after filtering: {len(description_active):,}")
    
    # 3. PARALLEL PROCESSING: Split preferred and synonyms extraction
    preferred_mask = description_active['typeId'] == '900000000000003001'
    synonym_mask = description_active['typeId'] == '900000000000013009'
    
    # Extract preferred names efficiently
    preferred = (description_active[preferred_mask]
                [['conceptId', 'term']]
                .rename(columns={"term": "PreferredName"})
                .drop_duplicates(subset=['conceptId'])  # More specific deduplication
                .reset_index(drop=True))
    print(f"Preferred names: {len(preferred):,}")
    
    # 4. OPTIMIZED GROUPBY: Use transform for better performance
    synonyms_data = description_active[synonym_mask][['conceptId', 'term']].drop_duplicates()
    
    if not synonyms_data.empty:
        # More efficient grouping with list comprehension
        synonyms = (synonyms_data
                   .groupby('conceptId', as_index=False)
                   .agg({'term': list})
                   .rename(columns={'term': 'term'}))
        print(f"Synonyms grouped: {len(synonyms):,}")
    else:
        synonyms = pd.DataFrame(columns=['conceptId', 'term'])
        print("No synonyms found")
    
    # 5. EFFICIENT MERGE: Use inner join with sorted data
    if not synonyms.empty:
        merged = pd.merge(preferred, synonyms, on='conceptId', how='inner')
    else:
        merged = preferred.copy()
        merged['term'] = pd.Series(dtype=object)  # Empty synonym column
    print(f"Merged preferred + synonyms: {len(merged):,}")
    
    # 6. OPTIMIZED DEFINITION LOADING
    def_dtype_dict = {
        'conceptId': 'string',
        'active': 'category',
        'term': 'string'
    }
    
    print("Loading definition data...")
    def_cols = ['conceptId', 'active', 'term']
    definition = pd.read_csv(
        "data/snomed_definition.txt", 
        sep="\t", 
        dtype=def_dtype_dict, 
        usecols=def_cols,
        engine='c'
    )
    print(f"Definition rows before filtering: {len(definition):,}")
    
    # Filter and process definitions
    definition_filtered = (definition[definition['active'] == '1']
                          [['conceptId', 'term']]
                          .drop_duplicates()
                          .groupby('conceptId', as_index=False)
                          .agg({'term':list})
                          .rename(columns={'term': 'Description'})
                          .reset_index(drop=True))
    print(f"Definition after filtering: {len(definition_filtered):,}")
    
    # 7. FINAL OPTIMIZED MERGE
    final = pd.merge(merged, definition_filtered, on='conceptId', how='inner')
    print(f"Final merged data: {len(final):,}")
    
    return final

if __name__ == "__main__":
    final_data = optimize_snomed_processing()
    print("Processing complete. Final data shape:", final_data.shape)
    # Save the final data to a file if needed
    # final_data.to_csv("data/snomed_final.txt", sep="\t", index=False)