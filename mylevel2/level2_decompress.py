import os
import math
import numpy as np
from PIL import Image

# LZW Decompression for Level 2 (Image Data)

def remove_padding(padded_encoded_data):
    #Removing the padding info byte and any trailing padding zeros.
    padding_info = padded_encoded_data[:8]
    encoded_data = padded_encoded_data[8:]
    extra_padding = int(padding_info, 2)
    if extra_padding != 0:
        encoded_data = encoded_data[:-1 * extra_padding]
    return encoded_data


def extract_image_info(bitstring):
    #Extract image width and height from the beginning of the binary string. Returns width, height, remaining_bitstring.
    width_bits = bitstring[:16]
    height_bits = bitstring[16:32]
    width = int(width_bits, 2)
    height = int(height_bits, 2)
    return width, height, bitstring[32:]


def extract_code_length_info(bitstring):
    #Extract the code length(1 byte) from the binary string.
    codelength_info = bitstring[:8]
    codelength = int(codelength_info, 2)
    return codelength, bitstring[8:]

def binary_string_to_int_list(bitstring, codelength):
    #Convert the binary string into a list of integer codes using fixed-width slices.
    int_codes = []
    for bits in range(0, len(bitstring), codelength):
        int_code = int(bitstring[bits: bits + codelength], 2)
        int_codes.append(int_code)
    return int_codes


def decode(encoded_values):
    #build the initial dictionary. map index -> single-pixel-value tuple
    dict_size = 256
    dictionary = {i: (i,) for i in range(dict_size)}

    #initialize w from the first encoded value
    w = (encoded_values.pop(0),)
    result = list(w)  #start with the first pixel value in the output

    for k in encoded_values:
        if k in dictionary:
            entry = dictionary[k]
        elif k == dict_size:
            #(istisna) entry is w + first element of w
            entry = w + (w[0],)
        else:
            raise ValueError('Bad compressed k: %s' % k)

        #add the entry's pixel values to the output
        result.extend(entry)

        #add new sequence to the dictionary: w + first element of entry
        dictionary[dict_size] = w + (entry[0],)
        dict_size += 1

        #update w to the current entry
        w = entry

    return result

def decompress_image(compressed_path, output_image_path):
    #decompression pipeline. Reads the .bin file, extracts metadata, decodes with LZW, rebuilds the image, and saves it.

    #Read the compressed file
    with open(compressed_path, 'rb') as f:
        compressed_data = f.read()

    #Create binary string from bytes
    from io import StringIO
    bit_string = StringIO()
    for byte in compressed_data:
        bits = bin(byte)[2:].rjust(8, '0')
        bit_string.write(bits)
    bit_string = bit_string.getvalue()

    #Remove padding
    bit_string = remove_padding(bit_string)
    #Extract image dimensions
    width, height, bit_string = extract_image_info(bit_string)
    #Extract code length
    codelength, bit_string = extract_code_length_info(bit_string)
    #Convert binary string to integer codes
    encoded_values = binary_string_to_int_list(bit_string, codelength)
    #Decode with LZW
    pixel_values = decode(encoded_values)
    #Reshape and save as image
    expected_pixels = width * height
    #trim any extra values that may result from padding artefacts
    pixel_values = pixel_values[:expected_pixels]

    pixel_array = np.array(pixel_values, dtype=np.uint8).reshape((height, width))
    restored_img = Image.fromarray(pixel_array, mode='L')
    restored_img.save(output_image_path)

    input_name = os.path.basename(compressed_path)
    output_name = os.path.basename(output_image_path)
    print(f'{input_name} is decompressed into {output_name}.')
    print(f'Restored Image Dimensions: {width} x {height}')

    return output_image_path


def compare_images(original_path, restored_path):
    #Compare the original and restored images pixel-by-pixel.
    original = Image.open(original_path)
    if original.mode != 'L':
        original = original.convert('L')
    restored = Image.open(restored_path)
    original_array = np.array(original)
    restored_array = np.array(restored)
    original_name = os.path.basename(original_path)
    restored_name = os.path.basename(restored_path)
    if np.array_equal(original_array, restored_array):
        print(f'{original_name} and {restored_name} are the same.')
    else:
        print(f'{original_name} and {restored_name} are NOT the same.')


# Main
if __name__ == '__main__':
    current_directory = os.path.dirname(os.path.realpath(__file__))
    project_root = os.path.dirname(current_directory)
    #test paths
    original_image = os.path.join(project_root, 'test_files', 'small_image_grayscale.bmp')
    compressed_bin = os.path.join(current_directory, 'small_image_grayscale_compressed.bin')
    restored_image = os.path.join(current_directory, 'small_image_grayscale_restored.bmp')
    # Decompress
    decompress_image(compressed_bin, restored_image)
    # Compare original and restored images
    compare_images(original_image, restored_image)

    print()

    original_image_big = os.path.join(project_root, 'test_files', 'big_image_grayscale.bmp')
    compressed_bin_big = os.path.join(current_directory, 'big_image_grayscale_compressed.bin')
    restored_image_big = os.path.join(current_directory, 'big_image_grayscale_restored.bmp')
    # Decompress
    decompress_image(compressed_bin_big, restored_image_big)
    # Compare original and restored images
    compare_images(original_image_big, restored_image_big)
