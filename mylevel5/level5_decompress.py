import os
import math
import numpy as np
from PIL import Image

#LZW Decompression for Level 5(RGB Color Image+Difference Image)

def remove_padding(padded_encoded_data):
    #Remove the padding info byte and any trailing padding zeros
    padding_info = padded_encoded_data[:8]
    encoded_data = padded_encoded_data[8:]
    extra_padding = int(padding_info, 2)
    if extra_padding != 0:
        encoded_data = encoded_data[:-1 * extra_padding]
    return encoded_data

def binary_string_to_int_list(bitstring, codelength):
    #Convert the binary string into a list of integer codes using fixed-width slices
    int_codes = []
    for bits in range(0, len(bitstring), codelength):
        int_code = int(bitstring[bits: bits + codelength], 2)
        int_codes.append(int_code)
    return int_codes

def decode(encoded_values):
    #LZW decode with 511-entry initial dictionary
    #The initial dictionary: index -> single-value tuple
    dict_size = 511
    dictionary = {i: (i,) for i in range(dict_size)}

    #initialize w
    w = (encoded_values.pop(0),)
    result = list(w)  #start with the first value in the output

    for k in encoded_values:
        if k in dictionary:
            entry = dictionary[k]
        elif k == dict_size:
            #(istisna) entry is w + first element of w
            entry = w + (w[0],)
        else:
            raise ValueError('Bad compressed k: %s' % k)

        #add the entry's values to the output
        result.extend(entry)

        #add new w + first element of entry
        dictionary[dict_size] = w + (entry[0],)
        dict_size += 1

        #update w to the current entry
        w = entry

    return result

def restore_from_difference_image(diff_array):
    #Unshift by subtracting 255. Reconstruct pixel values using cumulative sums:
    #diff[0][0] is the anchor pixel (original value)
    #First column: pixel[r][0] = pixel[r-1][0] + diff[r][0]
    #Each row: pixel[r][c] = pixel[r][c-1] + diff[r][c]
    height, width = diff_array.shape
    # unshift
    diff_unshifted = diff_array.astype(np.int16) - 255
    #reconstruct the original image
    restored = np.zeros((height, width), dtype=np.int16)
    #anchor pixel
    restored[0][0] = diff_unshifted[0][0]
    #first row: cumulative sum from left to right
    for c in range(1, width):
        restored[0][c] = restored[0][c - 1] + diff_unshifted[0][c]
    #remaining rows
    for r in range(1, height):
        #first column: cumulative sum from top to bottom
        restored[r][0] = restored[r - 1][0] + diff_unshifted[r][0]
        #rest of the row: cumulative sum from left to right
        for c in range(1, width):
            restored[r][c] = restored[r][c - 1] + diff_unshifted[r][c]

    #clamp to valid pixel range [0, 255]
    restored = np.clip(restored, 0, 255).astype(np.uint8)
    return restored

def decompress_image(compressed_path, output_image_path):
    #Main decompression pipeline for Level 5 (RGB + Difference Image)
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

    bit_string = remove_padding(bit_string)
    #header:
    #[width 16b][height 16b][codelength 8b][len_r 32b][len_g 32b][len_b 32b]
    pos = 0
    width = int(bit_string[pos:pos+16], 2); pos += 16
    height = int(bit_string[pos:pos+16], 2); pos += 16
    codelength = int(bit_string[pos:pos+8], 2); pos += 8
    len_r = int(bit_string[pos:pos+32], 2); pos += 32
    len_g = int(bit_string[pos:pos+32], 2); pos += 32
    len_b = int(bit_string[pos:pos+32], 2); pos += 32
    #Extract channel bit strings
    bits_r = bit_string[pos:pos+len_r]; pos += len_r
    bits_g = bit_string[pos:pos+len_g]; pos += len_g
    bits_b = bit_string[pos:pos+len_b]; pos += len_b

    #Convert binary strings to integer codes
    encoded_r = binary_string_to_int_list(bits_r, codelength)
    encoded_g = binary_string_to_int_list(bits_g, codelength)
    encoded_b = binary_string_to_int_list(bits_b, codelength)
    #Decode channels with LZW
    r_diff_vals = decode(encoded_r)
    g_diff_vals = decode(encoded_g)
    b_diff_vals = decode(encoded_b)

    #Reshape to 2D difference images
    expected_pixels = width * height
    r_diff_vals = r_diff_vals[:expected_pixels]
    g_diff_vals = g_diff_vals[:expected_pixels]
    b_diff_vals = b_diff_vals[:expected_pixels]

    r_diff_array = np.array(r_diff_vals, dtype=np.int16).reshape((height, width))
    g_diff_array = np.array(g_diff_vals, dtype=np.int16).reshape((height, width))
    b_diff_array = np.array(b_diff_vals, dtype=np.int16).reshape((height, width))

    #Restore original channels from difference images
    r_restored = restore_from_difference_image(r_diff_array)
    g_restored = restore_from_difference_image(g_diff_array)
    b_restored = restore_from_difference_image(b_diff_array)

    #Stack channels to form RGB image
    img_array = np.stack([r_restored, g_restored, b_restored], axis=2)
    restored_img = Image.fromarray(img_array, mode='RGB')
    restored_img.save(output_image_path)

    input_name = os.path.basename(compressed_path)
    output_name = os.path.basename(output_image_path)
    print(f'{input_name} is decompressed into {output_name}.')
    print(f'Restored Image Dimensions: {width} x {height}')

    return output_image_path


def compare_images(original_path, restored_path):
    #Compare the original and restored images pixel-by-pixel
    original = Image.open(original_path)
    if original.mode != 'RGB':
        original = original.convert('RGB')
    restored = Image.open(restored_path)
    if restored.mode != 'RGB':
        restored = restored.convert('RGB')
    original_array = np.array(original)
    restored_array = np.array(restored)
    original_name = os.path.basename(original_path)
    restored_name = os.path.basename(restored_path)
    if np.array_equal(original_array, restored_array):
        print(f'{original_name} and {restored_name} are the same.')
    else:
        print(f'{original_name} and {restored_name} are not the same.')


#Main
if __name__ == '__main__':
    current_directory = os.path.dirname(os.path.realpath(__file__))
    project_root = os.path.dirname(current_directory)
    #test paths
    original_image = os.path.join(project_root, 'test_files', 'small_image.bmp')
    compressed_bin = os.path.join(current_directory, 'small_image_compressed.bin')
    restored_image = os.path.join(current_directory, 'small_image_restored.bmp')
    #Decompress
    decompress_image(compressed_bin, restored_image)
    #Compare original and restored images
    compare_images(original_image, restored_image)

    print()

    original_image_big = os.path.join(project_root, 'test_files', 'big_image.bmp')
    compressed_bin_big = os.path.join(current_directory, 'big_image_compressed.bin')
    restored_image_big = os.path.join(current_directory, 'big_image_restored.bmp')
    #Decompress
    decompress_image(compressed_bin_big, restored_image_big)
    #Compare original and restored images
    compare_images(original_image_big, restored_image_big)
