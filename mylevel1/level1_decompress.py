import csv

# LZW Decompression for Level 1
# Decompresses a list of integer codes produced by LZW compression and saves
# the step-by-step dictionary table to a CSV file (level1_dict_decompress.csv).
# --------------------------------------------------------------------------

def decompress(compressed_codes):
    # build the initial dictionary by mapping the index values in the extended
    # ASCII table to their corresponding characters
    dict_size = 256
    dictionary = {i: chr(i) for i in range(dict_size)}

    # list to store the rows of the table for CSV output
    table_rows = []

    # perform the LZW decompression algorithm
    # initialize w as the character corresponding to the first encoded value
    w = chr(compressed_codes.pop(0))
    result = [w]

    # record the first entry
    table_rows.append({
        'w': 'NIL',
        'k': w,
        'Output': w,
        'Index': '',
        'Symbol': ''
    })

    # iterate over each encoded value in the list
    for k in compressed_codes:
        if k in dictionary:
            entry = dictionary[k]
        elif k == dict_size:
            entry = w + w[0]
        else:
            raise ValueError('Bad compressed k: %s' % k)

        # record the row
        table_rows.append({
            'w': w,
            'k': k,
            'Output': entry,
            'Index': dict_size,
            'Symbol': w + entry[0]
        })

        result.append(entry)

        # add new sequence to the dictionary
        dictionary[dict_size] = w + entry[0]
        dict_size += 1

        # update w to the current entry
        w = entry

    return ''.join(result), table_rows


def save_table_to_csv(table_rows, csv_filename):
    """Save the decompression table rows to a CSV file."""
    fieldnames = ['w', 'k', 'Output', 'Index', 'Symbol']
    with open(csv_filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for row in table_rows:
            writer.writerow(row)
    print(f"Decompression table saved to {csv_filename}")


# Main execution
if __name__ == '__main__':
    # These are the compressed codes for "ABRACADABRA"
    # (produced by running level1_compress.py)
    # We first compress to get the codes, then decompress
    from level1_compress import compress

    input_text = "ABRACADABRA"
    print(f"Original Text: {input_text}")
    print()

    # Get compressed codes
    compressed_codes, _ = compress(input_text)
    print(f"Compressed Codes: {compressed_codes}")
    print()

    # Decompress and get the table
    decompressed_text, table_rows = decompress(list(compressed_codes))

    # Save the table to CSV
    save_table_to_csv(table_rows, 'level1_dict_decompress.csv')

    # Print the decompressed output
    print(f"Decompressed Text: {decompressed_text}")
    print()

    # Print the table to the console as well
    print(f"{'w':<10} {'k':<5} {'Output':<10} {'Index':<10} {'Symbol':<10}")
    print('-' * 45)
    for row in table_rows:
        print(f"{str(row['w']):<10} {str(row['k']):<5} {str(row['Output']):<10} {str(row['Index']):<10} {str(row['Symbol']):<10}")
