import os
import math
import struct
import numpy as np
from PIL import Image

# LZW Compression for Level 2 (Image Data)
# Compresses a grayscale image file using LZW.

def read_image(image_path):
    img = Image.open(image_path)
    #to grayscale if not already
    if img.mode != 'L':
        img = img.convert('L')
    return img

def image_to_flat_pixels(img):
    img_array = np.array(img)
    return img_array.flatten().tolist(), img_array.shape

def compute_entropy(pixel_values):
    #the entropy H = -sum( p(a_i) * log2(p(a_i)) ).
    total = len(pixel_values)
    #occurrences of each pixel value
    freq = {}
    for v in pixel_values:
        freq[v] = freq.get(v, 0) + 1
    entropy = 0.0
    for count in freq.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)
    return entropy

def encode(pixel_values):
    #Use tuples as dictionary keys. Return list_of_integer_codes, codelength.
    
    #build the dictionary
    dict_size = 256
    dictionary = {(i,): i for i in range(dict_size)}
    w = ()  #empty tuple
    result = []  #encoded integer codes

    for pixel in pixel_values:
        k = pixel  #current pixel val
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
    #Convert the list into fixedwidth codes
    bits = []
    for num in int_list:
        for n in range(codelength):
            if num & (1 << (codelength - 1 - n)):
                bits.append('1')
            else:
                bits.append('0')
    return ''.join(bits)

def add_code_length_info(bitstring, codelength):
    #the code length(1 byte) to the binary string
    codelength_info = '{0:08b}'.format(codelength)
    return codelength_info + bitstring

def add_image_info(bitstring, width, height):
    #image width and height to the binary string so the decompressor can reconstruct the image dimensions.
   
    # width as 16-bit
    width_bits = '{0:016b}'.format(width)

    # height as 16-bit
    height_bits = '{0:016b}'.format(height)
    return width_bits + height_bits + bitstring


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
    #main pipeline for the grayscale image.

    #Read the image
    img = read_image(image_path)
    pixel_values, img_shape = image_to_flat_pixels(img)
    height, width = img_shape[0], img_shape[1]
    #Compute entropy
    entropy = compute_entropy(pixel_values)
    #Encode with LZW
    encoded_values, codelength = encode(pixel_values)
    #Convert integer codes to binary string
    binary_str = int_list_to_binary_string(encoded_values, codelength)
    #Prepend code length info
    binary_str = add_code_length_info(binary_str, codelength)
    #Prepend image dimensions (width, height)
    binary_str = add_image_info(binary_str, width, height)
    #Pad to a multiple of 8
    padded_str = pad_encoded_data(binary_str)
    #Convert to byte array and write
    byte_array = get_byte_array(padded_str)
    with open(output_path, 'wb') as f:
        f.write(bytes(byte_array))

    #Print
    input_name = os.path.basename(image_path)
    output_name = os.path.basename(output_path)
    original_size = len(pixel_values)  #one byte per pixel
    compressed_size = len(byte_array)
    total_bits = len(encoded_values) * codelength
    avg_code_length = total_bits / len(pixel_values)
    compression_ratio = compressed_size / original_size

    print(f'{input_name} is compressed into {output_name}.')
    print(f'Image Dimensions: {width} x {height}')
    print(f'Original Size: {original_size:,d} bytes')
    print(f'Entropy: {entropy:.4f} bits/symbol')
    print(f'Code Length: {codelength}')
    print(f'Average Code Length: {avg_code_length:.4f} bits/symbol')
    print(f'Compressed Size: {compressed_size:,d} bytes')
    print(f'Compression Ratio: {compression_ratio:.4f}')

    return output_path

# Main
if __name__ == '__main__':
    current_directory = os.path.dirname(os.path.realpath(__file__))
    project_root = os.path.dirname(current_directory)
    #test paths
    input_image = os.path.join(project_root, 'test_files', 'small_image_grayscale.bmp')
    output_bin = os.path.join(current_directory, 'small_image_grayscale_compressed.bin')
    compress_image(input_image, output_bin)
    print()
    input_image_big = os.path.join(project_root, 'test_files', 'big_image_grayscale.bmp')
    output_bin_big = os.path.join(current_directory, 'big_image_grayscale_compressed.bin')
    compress_image(input_image_big, output_bin_big)
