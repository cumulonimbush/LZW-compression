import os
import math
import numpy as np
from PIL import Image

#LZW Compression for Level 5(RGB Color Image + Difference Image)

def read_image(image_path):
    img = Image.open(image_path)
    #ensure RGB
    if img.mode != 'RGB':
        img = img.convert('RGB')
    return img

def compute_difference_image(channel_array):
    #Row-wise: diff[r][c] = pixel[r][c] - pixel[r][c-1] for c >= 1
    #First column: diff[r][0] = pixel[r][0] - pixel[r-1][0] for r >= 1
    #diff[0][0] = pixel[0][0] (anchor, don't change)
    #Shift by +255 to make non-negative (range [0, 510]).
    height, width = channel_array.shape
    diff = np.zeros((height, width), dtype=np.int16)

    #anchor pixel (top-left corner)
    diff[0][0] = channel_array[0][0]

    #first row: row-wise differences starting from the second pixel
    for c in range(1, width):
        diff[0][c] = int(channel_array[0][c]) - int(channel_array[0][c - 1])

    #remaining rows
    for r in range(1, height):
        #first column: column-wise difference
        diff[r][0] = int(channel_array[r][0]) - int(channel_array[r - 1][0])
        #rest of the row: row-wise differences
        for c in range(1, width):
            diff[r][c] = int(channel_array[r][c]) - int(channel_array[r][c - 1])

    #shift all values by +255
    diff = diff + 255

    return diff

def compute_entropy(values):
    #the entropy H = -sum( p(a_i) * log2(p(a_i)) )
    total = len(values)
    freq = {}
    for v in values:
        freq[v] = freq.get(v, 0) + 1
    entropy = 0.0
    for count in freq.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)
    return entropy

def encode(pixel_values):
    #LZW encode list of integer values. Returns list_of_integer_codes, codelength.
    dict_size = 511
    dictionary = {(i,): i for i in range(dict_size)}
    w = ()  #empty tuple
    result = []  #encoded integer codes

    for pixel in pixel_values:
        k = pixel
        wk = w + (k,)
        if wk in dictionary:
            w = wk  #keep extending
        else:
            #output the code for w
            result.append(dictionary[w])
            #add the new sequence to the dictionary
            dictionary[wk] = dict_size
            dict_size += 1
            #reset w
            w = (k,)

    #output the code for the remaining sequence
    if w:
        result.append(dictionary[w])

    #code length
    codelength = math.ceil(math.log2(len(dictionary)))

    return result, codelength

def int_list_to_binary_string(int_list, codelength):
    #the list into fixed-width binary codes
    bits = []
    for num in int_list:
        for n in range(codelength):
            if num & (1 << (codelength - 1 - n)):
                bits.append('1')
            else:
                bits.append('0')
    return ''.join(bits)

def pad_encoded_data(encoded_data):
    #Pad the binary string to a multiple of 8 bits
    if len(encoded_data) % 8 != 0:
        extra_bits = 8 - len(encoded_data) % 8
        encoded_data += '0' * extra_bits
    else:
        extra_bits = 0
    padding_info = '{0:08b}'.format(extra_bits)
    return padding_info + encoded_data

def get_byte_array(padded_encoded_data):
    #Convert padded binary string into bytearray
    if len(padded_encoded_data) % 8 != 0:
        print('The compressed data is not padded properly!')
        exit(0)
    b = bytearray()
    for i in range(0, len(padded_encoded_data), 8):
        byte = padded_encoded_data[i: i + 8]
        b.append(int(byte, 2))
    return b

def compress_image(image_path, output_path):
    #Main compression pipeline for Level 5 (RGB + Difference Image)
    #Read the image
    img = read_image(image_path)
    img_array = np.array(img)
    height, width = img_array.shape[0], img_array.shape[1]

    #Separate R, G, B channels and compute difference image for each
    r_channel = img_array[:, :, 0]
    g_channel = img_array[:, :, 1]
    b_channel = img_array[:, :, 2]

    diff_r = compute_difference_image(r_channel)
    diff_g = compute_difference_image(g_channel)
    diff_b = compute_difference_image(b_channel)

    #Flatten difference images for LZW encoding
    r_vals = diff_r.flatten().tolist()
    g_vals = diff_g.flatten().tolist()
    b_vals = diff_b.flatten().tolist()
    total_pixels = height * width

    #Compute entropy for each channel
    entropy_r = compute_entropy(r_vals)
    entropy_g = compute_entropy(g_vals)
    entropy_b = compute_entropy(b_vals)

    #Encode each channel with LZW
    encoded_r, cl_r = encode(r_vals)
    encoded_g, cl_g = encode(g_vals)
    encoded_b, cl_b = encode(b_vals)

    #Use the maximum code length across channels for uniform encoding
    codelength = max(cl_r, cl_g, cl_b)

    #Convert each channel's codes to binary strings
    bits_r = int_list_to_binary_string(encoded_r, codelength)
    bits_g = int_list_to_binary_string(encoded_g, codelength)
    bits_b = int_list_to_binary_string(encoded_b, codelength)

    #Build the binary file:
    #[width 16b][height 16b][codelength 8b][len_r 32b][len_g 32b][len_b 32b][bits_r][bits_g][bits_b]
    header = ''
    header += '{0:016b}'.format(width)
    header += '{0:016b}'.format(height)
    header += '{0:08b}'.format(codelength)
    header += '{0:032b}'.format(len(bits_r))
    header += '{0:032b}'.format(len(bits_g))
    header += '{0:032b}'.format(len(bits_b))

    full_bitstring = header + bits_r + bits_g + bits_b

    #Pad to a multiple of 8
    padded_str = pad_encoded_data(full_bitstring)
    #Convert to byte array and write
    byte_array = get_byte_array(padded_str)
    with open(output_path, 'wb') as f:
        f.write(bytes(byte_array))

    #Print metrics
    input_name = os.path.basename(image_path)
    output_name = os.path.basename(output_path)
    original_size = total_pixels * 3  #3 bytes per pixel (RGB)
    compressed_size = len(byte_array)
    total_bits = (len(encoded_r) + len(encoded_g) + len(encoded_b)) * codelength
    avg_code_length = total_bits / (total_pixels * 3)
    compression_ratio = compressed_size / original_size

    #Combined entropy (weighted average across channels)
    entropy_avg = (entropy_r + entropy_g + entropy_b) / 3

    print(f'{input_name} is compressed into {output_name}.')
    print(f'Image Dimensions: {width} x {height}')
    print(f'Original Size: {original_size:,d} bytes')
    print(f'Entropy (R): {entropy_r:.4f} bits/symbol')
    print(f'Entropy (G): {entropy_g:.4f} bits/symbol')
    print(f'Entropy (B): {entropy_b:.4f} bits/symbol')
    print(f'Average Entropy: {entropy_avg:.4f} bits/symbol')
    print(f'Code Length: {codelength}')
    print(f'Average Code Length: {avg_code_length:.4f} bits/symbol')
    print(f'Compressed Size: {compressed_size:,d} bytes')
    print(f'Compression Ratio: {compression_ratio:.4f}')

    return output_path

#Main
if __name__ == '__main__':
    current_directory = os.path.dirname(os.path.realpath(__file__))
    project_root = os.path.dirname(current_directory)
    #test paths
    input_image = os.path.join(project_root, 'test_files', 'small_image.bmp')
    output_bin = os.path.join(current_directory, 'small_image_compressed.bin')
    compress_image(input_image, output_bin)

    print()

    input_image_big = os.path.join(project_root, 'test_files', 'big_image.bmp')
    output_bin_big = os.path.join(current_directory, 'big_image_compressed.bin')
    compress_image(input_image_big, output_bin_big)
