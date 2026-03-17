import os, sys, math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image
import numpy as np

current_directory = os.path.dirname(os.path.realpath(__file__))
project_root = os.path.dirname(current_directory)
sys.path.insert(0, project_root)

from LZW import LZWCoding
from mylevel2.level2_compress import compress_image as l2_compress
from mylevel2.level2_decompress import decompress_image as l2_decompress
from mylevel3.level3_compress import compress_image as l3_compress
from mylevel3.level3_decompress import decompress_image as l3_decompress
from mylevel4.level4_compress import compress_image as l4_compress
from mylevel4.level4_decompress import decompress_image as l4_decompress
from mylevel5.level5_compress import compress_image as l5_compress
from mylevel5.level5_decompress import decompress_image as l5_decompress

METHODS = [
    'Text',
    'Gray Image without Difference',
    'Gray Image with Difference',
    'Colored Image without Difference',
    'Colored Image with Difference',
]
COMPRESS_FN = {1: None, 2: l2_compress, 3: l3_compress, 4: l4_compress, 5: l5_compress}
DECOMPRESS_FN = {1: None, 2: l2_decompress, 3: l3_decompress, 4: l4_decompress, 5: l5_decompress}


def compute_entropy(values):
    total = len(values)
    freq = {}
    for v in values:
        freq[v] = freq.get(v, 0) + 1
    h = 0.0
    for c in freq.values():
        p = c / total
        if p > 0:
            h -= p * math.log2(p)
    return h


def compress_text(input_path, output_path):
    with open(input_path, 'r') as f:
        text = f.read()
    lzw = LZWCoding('_tmp', 'text')
    codes = lzw.encode(text)
    bs = lzw.int_list_to_binary_string(codes)
    bs = lzw.add_code_length_info(bs)
    bs = lzw.pad_encoded_data(bs)
    ba = lzw.get_byte_array(bs)
    with open(output_path, 'wb') as f:
        f.write(bytes(ba))
    n = len(text)
    cl = lzw.codelength
    return {
        'entropy': compute_entropy(list(text)),
        'codelength': cl,
        'avg_code_length': len(codes) * cl / n if n else 0,
        'original_size': n,
        'compressed_size': len(ba),
        'compression_ratio': len(ba) / n if n else 0,
    }


def decompress_text(input_path, output_path):
    with open(input_path, 'rb') as f:
        data = f.read()
    from io import StringIO
    bits = StringIO()
    for b in data:
        bits.write(bin(b)[2:].rjust(8, '0'))
    bits = bits.getvalue()
    lzw = LZWCoding('_tmp', 'text')
    bits = lzw.remove_padding(bits)
    bits = lzw.extract_code_length_info(bits)
    codes = lzw.binary_string_to_int_list(bits)
    text = lzw.decode(codes)
    with open(output_path, 'w') as f:
        f.write(text)
    return text


def compress_image_metrics(input_path, output_path, level):
    img = Image.open(input_path)
    if level in (2, 3):
        if img.mode != 'L':
            img = img.convert('L')
    else:
        if img.mode != 'RGB':
            img = img.convert('RGB')
    pixels = np.array(img).flatten().tolist()
    entropy = compute_entropy(pixels)
    orig_size = os.path.getsize(input_path)
    COMPRESS_FN[level](input_path, output_path)
    comp_size = os.path.getsize(output_path)
    # parse codelength from compressed file header
    with open(output_path, 'rb') as f:
        raw = f.read()
    from io import StringIO
    bs = StringIO()
    for b in raw:
        bs.write(bin(b)[2:].rjust(8, '0'))
    bs = bs.getvalue()
    pad = int(bs[:8], 2)
    inner = bs[8:]
    if pad:
        inner = inner[:-pad]
    inner = inner[32:]  # skip width+height
    cl = int(inner[:8], 2)
    inner = inner[8:]
    if level in (2, 3):
        total_symbols = img.size[0] * img.size[1]
        n_codes = len(inner) // cl if cl else 0
    else:
        lr = int(inner[:32], 2); inner = inner[32:]
        lg = int(inner[:32], 2); inner = inner[32:]
        lb = int(inner[:32], 2)
        n_codes = (lr + lg + lb) // cl if cl else 0
        total_symbols = img.size[0] * img.size[1] * 3
    return {
        'entropy': entropy, 'codelength': cl,
        'avg_code_length': n_codes * cl / total_symbols if total_symbols else 0,
        'original_size': orig_size, 'compressed_size': comp_size,
        'compression_ratio': comp_size / orig_size if orig_size else 0,
    }


def start():
    gui = tk.Tk()
    gui.title('LZW Compression/Decompression')

    selected_file = tk.StringVar(value='')

    #File selection
    file_label = tk.Label(gui, text='No file selected', anchor='w', width=50)
    file_label.grid(row=0, column=0, columnspan=2, padx=10, pady=5, sticky='w')

    def browse():
        path = filedialog.askopenfilename(
            initialdir=project_root, title='Select a file',
            filetypes=[('All supported', '*.bmp *.txt *.bin')])
        if path:
            selected_file.set(path)
            file_label.config(text=os.path.basename(path))

    tk.Button(gui, text='Browse File', command=browse).grid(
        row=0, column=2, padx=10, pady=5)

    #Method dropdown
    tk.Label(gui, text='Method:').grid(row=1, column=0, padx=10, sticky='w')
    method_combo = ttk.Combobox(gui, values=METHODS, state='readonly', width=35)
    method_combo.current(0)
    method_combo.grid(row=1, column=1, columnspan=2, padx=10, pady=5, sticky='w')

    #Buttons
    tk.Button(gui, text='Compress', command=lambda: do_compress()).grid(
        row=2, column=0, padx=10, pady=5)
    tk.Button(gui, text='Decompress', command=lambda: do_decompress()).grid(
        row=2, column=1, padx=10, pady=5)

    #Metrics
    tk.Label(gui, text='Metrics:').grid(row=3, column=0, padx=10, sticky='w')
    metrics_text = tk.Text(gui, height=7, width=55, state='disabled')
    metrics_text.grid(row=4, column=0, columnspan=3, padx=10, pady=(0, 10))

    def show_metrics(m):
        metrics_text.config(state='normal')
        metrics_text.delete('1.0', tk.END)
        metrics_text.insert(tk.END,
            f"Entropy:            {m['entropy']:.4f} bits/symbol\n"
            f"Code Length:         {m['codelength']}\n"
            f"Avg Code Length:     {m['avg_code_length']:.4f} bits/symbol\n"
            f"Original Size:       {m['original_size']:,d} bytes\n"
            f"Compressed Size:     {m['compressed_size']:,d} bytes\n"
            f"Compression Ratio:   {m['compression_ratio']:.4f}\n")
        metrics_text.config(state='disabled')

    def get_level():
        return METHODS.index(method_combo.get()) + 1

    def do_compress():
        path = selected_file.get()
        if not path:
            messagebox.showinfo('Warning', 'Select a file first.'); return
        level = get_level()
        if level == 1:
            if not path.lower().endswith('.txt'):
                messagebox.showwarning('Warning', 'Select a .txt file.'); return
            out = filedialog.asksaveasfilename(defaultextension='.bin',
                filetypes=[('Binary', '*.bin')])
            if not out: return
            show_metrics(compress_text(path, out))
        else:
            if not path.lower().endswith('.bmp'):
                messagebox.showwarning('Warning', 'Select a .bmp file.'); return
            out = filedialog.asksaveasfilename(defaultextension='.bin',
                filetypes=[('Binary', '*.bin')])
            if not out: return
            show_metrics(compress_image_metrics(path, out, level))
        messagebox.showinfo('Done', f'Saved to {os.path.basename(out)}')

    def do_decompress():
        path = selected_file.get()
        if not path or not path.lower().endswith('.bin'):
            messagebox.showinfo('Warning', 'Select a .bin file.'); return
        level = get_level()
        if level == 1:
            out = filedialog.asksaveasfilename(defaultextension='.txt',
                filetypes=[('Text', '*.txt')])
            if not out: return
            text = decompress_text(path, out)
            metrics_text.config(state='normal')
            metrics_text.delete('1.0', tk.END)
            metrics_text.insert(tk.END, f'Decompressed ({len(text)} chars):\n{text[:500]}')
            metrics_text.config(state='disabled')
        else:
            out = filedialog.asksaveasfilename(defaultextension='.bmp',
                filetypes=[('BMP', '*.bmp')])
            if not out: return
            DECOMPRESS_FN[level](path, out)
            metrics_text.config(state='normal')
            metrics_text.delete('1.0', tk.END)
            metrics_text.insert(tk.END, f'Decompressed to: {out}')
            metrics_text.config(state='disabled')
        messagebox.showinfo('Done', f'Saved to {os.path.basename(out)}')

    gui.mainloop()


if __name__ == '__main__':
    start()
