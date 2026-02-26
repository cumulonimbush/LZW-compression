import csv

# LZW Compression for Level 1
# Compresses the input text "ABRACADABRA" and saves the step-by-step
# --------------------------------------------------------------------------

def compress(uncompressed_data):
    # build the initial dictionary by mapping the characters in the extended
    # ASCII table to their indexes
    dict_size = 256
    dictionary = {chr(i): i for i in range(dict_size)}

    # list to store the rows of the table for CSV output
    table_rows = []

    # perform the LZW compression algorithm
    w = ''  # initialize a variable to store the current sequence
    result = []  # initialize a list to store the encoded values to output

    # iterate over each character in the input data
    for k in uncompressed_data:
        wk = w + k
        if wk in dictionary:  # if wk exists in the dictionary
            # record the row with no output (wk found in dictionary)
            table_rows.append({
                'w': w if w != '' else 'NIL',
                'k': k,
                'Output': '',
                'Index': '',
                'Symbol': ''
            })
            w = wk  # update the sequence by adding the current item
        else:  # wk is not in the dictionary
            # add the code for w to the result list
            result.append(dictionary[w])
            # record the row with the output, new index, and new symbol
            table_rows.append({
                'w': w,
                'k': k,
                'Output': dictionary[w],
                'Index': dict_size,
                'Symbol': wk
            })
            # add wk (the new sequence) to the dictionary
            dictionary[wk] = dict_size
            dict_size += 1
            # reset w to the current character
            w = k

    # add the code for the remaining sequence
    if w:
        result.append(dictionary[w])
        table_rows.append({
            'w': w,
            'k': 'EOF',
            'Output': dictionary[w],
            'Index': '',
            'Symbol': ''
        })

    return result, table_rows


def save_table_to_csv(table_rows, csv_filename):
    """Save the compression table rows to a CSV file."""
    fieldnames = ['w', 'k', 'Output', 'Index', 'Symbol']
    with open(csv_filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for row in table_rows:
            writer.writerow(row)
    print(f"Compression table saved to {csv_filename}")


# Main execution
if __name__ == '__main__':
    input_text = "ABRACADABRA"
    print(f"Input String: {input_text}")
    print()

    # Compress and get the table
    compressed_codes, table_rows = compress(input_text)

    # Save the table to CSV
    save_table_to_csv(table_rows, 'level1_dict_compress.csv')

    # Print the compressed output
    print(f"Compressed Output (integer codes): {compressed_codes}")
    print()

    # Print the table to the console as well
    print(f"{'w':<10} {'k':<5} {'Output':<10} {'Index':<10} {'Symbol':<10}")
    print('-' * 45)
    for row in table_rows:
        print(f"{str(row['w']):<10} {str(row['k']):<5} {str(row['Output']):<10} {str(row['Index']):<10} {str(row['Symbol']):<10}")
