"""
Academic Image Processing Application
======================================
Student 1: AUNG MYINT MYAT - Image Enhancement (Histogram & Spatial/Frequency Filtering)
Student 2: SWAN HTET - Segmentation & Edge Detection
Student 3: ARKAR PYAE PHYO - Geometric Transformations
"""

from flask import Flask, render_template, request, jsonify, send_file
import cv2
import numpy as np
from ultralytics import YOLO
import io
import base64
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)

# Rate limiting
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://"
)

# Global variables
uploaded_image = None
processed_image = None  # Store the last processed image
detector = None

# Initialize YOLO
try:
    detector = YOLO('yolo11n.pt')
    print("✓ YOLOv11 loaded successfully")
except:
    try:
        detector = YOLO('yolov8n.pt')
        print("✓ YOLOv8 loaded successfully")
    except:
        print("⚠ YOLO not available")

# ============================================================================
# ======================= STUDENT 1: AUNG MYINT MYAT =========================
# ============================================================================
# Image Enhancement, Histogram Processing, Spatial & Frequency Domain Filtering
# ============================================================================

def mod1_hist_equalize(input_img):
    """Histogram Equalization"""
    if len(input_img.shape) == 3:
        yuv = cv2.cvtColor(input_img, cv2.COLOR_BGR2YUV)
        yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
        return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
    else:
        return cv2.equalizeHist(input_img)

def mod1_adjust_contrast(input_img, brightness=0, contrast=1.0):
    """Adjust Brightness and Contrast"""
    return cv2.convertScaleAbs(input_img, alpha=contrast, beta=brightness)

def mod1_filter_mean(input_img, kernel_size=5):
    """Mean (Averaging) Filter"""
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.blur(input_img, (kernel_size, kernel_size))

def mod1_filter_median(input_img, kernel_size=5):
    """Median Filter"""
    if kernel_size % 2 == 0:
        kernel_size += 1
    return cv2.medianBlur(input_img, kernel_size)

def mod1_filter_laplacian(input_img, alpha=1.5):
    """Laplacian Sharpening Filter"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    laplacian = np.uint8(np.absolute(laplacian))
    
    if len(input_img.shape) == 3:
        sharpened = cv2.addWeighted(input_img, 1, cv2.cvtColor(laplacian, cv2.COLOR_GRAY2BGR), alpha, 0)
    else:
        sharpened = cv2.addWeighted(input_img, 1, laplacian, alpha, 0)
    return sharpened

def mod1_filter_highpass(input_img, strength=1.0):
    """High-pass Sharpening Filter"""
    kernel = np.array([[-1,-1,-1], 
                       [-1, 9,-1], 
                       [-1,-1,-1]]) * strength
    return cv2.filter2D(input_img, -1, kernel)

def mod1_freq_filter(input_img, filter_type='lowpass', cutoff=30):
    """Frequency Domain Filtering"""
    # Convert to grayscale if needed
    if len(input_img.shape) == 3:
        gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY)
    else:
        gray = input_img
    
    # FFT
    dft = cv2.dft(np.float32(gray), flags=cv2.DFT_COMPLEX_OUTPUT)
    dft_shift = np.fft.fftshift(dft)
    
    # Create mask
    rows, cols = gray.shape
    crow, ccol = rows // 2, cols // 2
    mask = np.zeros((rows, cols, 2), np.uint8)
    
    if filter_type == 'lowpass':
        cv2.circle(mask, (ccol, crow), cutoff, (1, 1), -1)
    elif filter_type == 'highpass':
        mask = np.ones((rows, cols, 2), np.uint8)
        cv2.circle(mask, (ccol, crow), cutoff, (0, 0), -1)
    elif filter_type == 'bandpass':
        cv2.circle(mask, (ccol, crow), cutoff + 20, (1, 1), -1)
        cv2.circle(mask, (ccol, crow), cutoff, (0, 0), -1)
    
    # Apply mask and inverse FFT
    fshift = dft_shift * mask
    f_ishift = np.fft.ifftshift(fshift)
    img_back = cv2.idft(f_ishift)
    img_back = cv2.magnitude(img_back[:,:,0], img_back[:,:,1])
    
    # Normalize
    cv2.normalize(img_back, img_back, 0, 255, cv2.NORM_MINMAX)
    result = np.uint8(img_back)
    
    # Convert back to BGR if input was color
    if len(input_img.shape) == 3:
        result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
    
    return result

# ============================================================================
# ========================== STUDENT 2: SWAN HTET ============================
# ============================================================================
# Segmentation, Edge Detection & Morphological Operations
# ============================================================================

def mod2_edge_sobel(input_img, threshold=50):
    """Sobel Edge Detection"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    
    sobel = np.sqrt(sobelx**2 + sobely**2)
    sobel = np.uint8(sobel / sobel.max() * 255)
    
    _, edges = cv2.threshold(sobel, threshold, 255, cv2.THRESH_BINARY)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_edge_prewitt(input_img, threshold=50):
    """Prewitt Edge Detection"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    kernelx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]])
    kernely = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]])
    
    prewittx = cv2.filter2D(gray, -1, kernelx)
    prewitty = cv2.filter2D(gray, -1, kernely)
    
    prewitt = np.sqrt(prewittx**2 + prewitty**2)
    prewitt = np.uint8(prewitt / prewitt.max() * 255)
    
    _, edges = cv2.threshold(prewitt, threshold, 255, cv2.THRESH_BINARY)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_edge_canny(input_img, low_thresh=50, high_thresh=150):
    """Canny Edge Detection"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    edges = cv2.Canny(gray, low_thresh, high_thresh)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_segment_otsu(input_img):
    """Otsu's Thresholding"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
    return thresh

def mod2_segment_adaptive(input_img, block_size=11, c=2):
    """Adaptive Thresholding"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    if block_size % 2 == 0:
        block_size += 1
    
    adaptive = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                     cv2.THRESH_BINARY, block_size, c)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(adaptive, cv2.COLOR_GRAY2BGR)
    return adaptive

def mod2_morph_dilate(input_img, kernel_size=5):
    """Morphological Dilation"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    dilated = cv2.dilate(gray, kernel, iterations=1)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(dilated, cv2.COLOR_GRAY2BGR)
    return dilated

def mod2_morph_erode(input_img, kernel_size=5):
    """Morphological Erosion"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    eroded = cv2.erode(gray, kernel, iterations=1)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(eroded, cv2.COLOR_GRAY2BGR)
    return eroded

def mod2_morph_open(input_img, kernel_size=5):
    """Morphological Opening"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    opened = cv2.morphologyEx(gray, cv2.MORPH_OPEN, kernel)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(opened, cv2.COLOR_GRAY2BGR)
    return opened

def mod2_morph_close(input_img, kernel_size=5):
    """Morphological Closing"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    closed = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(closed, cv2.COLOR_GRAY2BGR)
    return closed

# ============================================================================
# ===================== STUDENT 3: ARKAR PYAE PHYO ===========================
# ============================================================================
# Geometric Transformations (Translate, Scale, Rotate, Flip)
# ============================================================================

def mod3_transform_translate(input_img, tx, ty):
    """Translate (Shift) Image"""
    rows, cols = input_img.shape[:2]
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    return cv2.warpAffine(input_img, M, (cols, rows))

def mod3_transform_scale(input_img, sx, sy):
    """Scale Image"""
    rows, cols = input_img.shape[:2]
    return cv2.resize(input_img, None, fx=sx, fy=sy, interpolation=cv2.INTER_LINEAR)

def mod3_transform_rotate(input_img, angle):
    """Rotate Image"""
    rows, cols = input_img.shape[:2]
    center = (cols // 2, rows // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(input_img, M, (cols, rows))

def mod3_transform_affine(input_img, points_src, points_dst):
    """Affine Transformation"""
    rows, cols = input_img.shape[:2]
    M = cv2.getAffineTransform(points_src, points_dst)
    return cv2.warpAffine(input_img, M, (cols, rows))

def mod3_transform_perspective(input_img, points_src, points_dst):
    """Perspective Transformation"""
    rows, cols = input_img.shape[:2]
    M = cv2.getPerspectiveTransform(points_src, points_dst)
    return cv2.warpPerspective(input_img, M, (cols, rows))

def mod3_transform_flip(input_img, direction='horizontal'):
    """Flip Image"""
    if direction == 'horizontal':
        return cv2.flip(input_img, 1)
    elif direction == 'vertical':
        return cv2.flip(input_img, 0)
    else:  # both
        return cv2.flip(input_img, -1)

# ============================================================================
# OBJECT DETECTION (YOLO)
# ============================================================================

def detect_objects(input_img, conf_threshold=0.25):
    """Detect objects using YOLO"""
    if detector is None:
        return input_img, 0
    
    results = detector(input_img, conf=conf_threshold, verbose=False)
    annotated = results[0].plot()
    object_count = len(results[0].boxes)
    
    return annotated, object_count

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def encode_image(img):
    """Encode image to base64"""
    _, buffer = cv2.imencode('.jpg', img)
    img_str = base64.b64encode(buffer).decode('utf-8')
    return f"data:image/jpeg;base64,{img_str}"

# ============================================================================
# FLASK ROUTES
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload_image', methods=['POST'])
@limiter.limit("20 per minute")
def upload_image():
    global uploaded_image
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'})
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'})
    
    try:
        file_bytes = np.frombuffer(file.read(), np.uint8)
        uploaded_image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        if uploaded_image is None:
            return jsonify({'success': False, 'error': 'Invalid image file'})
        
        # Resize if too large
        max_dim = 1024
        height, width = uploaded_image.shape[:2]
        if max(height, width) > max_dim:
            scale = max_dim / max(height, width)
            new_width = int(width * scale)
            new_height = int(height * scale)
            uploaded_image = cv2.resize(uploaded_image, (new_width, new_height))
        
        # Return original image
        img_encoded = encode_image(uploaded_image)
        return jsonify({
            'success': True,
            'original': img_encoded,
            'processed': img_encoded
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/apply_filter', methods=['POST'])
@limiter.limit("60 per minute")
def apply_filter():
    global uploaded_image, processed_image
    
    if uploaded_image is None:
        return jsonify({'success': False, 'error': 'No image uploaded'})
    
    try:
        data = request.json
        filter_name = data.get('filter')
        params = data.get('params', {})
        
        # Apply filter based on student module
        if filter_name == 'hist_equalize':
            processed = mod1_hist_equalize(uploaded_image)
        elif filter_name == 'adjust_contrast':
            processed = mod1_adjust_contrast(uploaded_image, 
                                            params.get('brightness', 0),
                                            params.get('contrast', 1.0))
        elif filter_name == 'mean_filter':
            processed = mod1_filter_mean(uploaded_image, params.get('kernel_size', 5))
        elif filter_name == 'median_filter':
            processed = mod1_filter_median(uploaded_image, params.get('kernel_size', 5))
        elif filter_name == 'laplacian':
            processed = mod1_filter_laplacian(uploaded_image, params.get('alpha', 1.5))
        elif filter_name == 'highpass':
            processed = mod1_filter_highpass(uploaded_image, params.get('strength', 1.0))
        elif filter_name == 'freq_lowpass':
            processed = mod1_freq_filter(uploaded_image, 'lowpass', params.get('cutoff', 30))
        elif filter_name == 'freq_highpass':
            processed = mod1_freq_filter(uploaded_image, 'highpass', params.get('cutoff', 30))
        elif filter_name == 'freq_bandpass':
            processed = mod1_freq_filter(uploaded_image, 'bandpass', params.get('cutoff', 30))
        
        # Student 2 filters
        elif filter_name == 'sobel':
            processed = mod2_edge_sobel(uploaded_image, params.get('threshold', 50))
        elif filter_name == 'prewitt':
            processed = mod2_edge_prewitt(uploaded_image, params.get('threshold', 50))
        elif filter_name == 'canny':
            processed = mod2_edge_canny(uploaded_image, 
                                       params.get('low', 50), 
                                       params.get('high', 150))
        elif filter_name == 'otsu':
            processed = mod2_segment_otsu(uploaded_image)
        elif filter_name == 'adaptive_thresh':
            processed = mod2_segment_adaptive(uploaded_image, 
                                             params.get('block_size', 11),
                                             params.get('c', 2))
        elif filter_name == 'dilate':
            processed = mod2_morph_dilate(uploaded_image, params.get('kernel_size', 5))
        elif filter_name == 'erode':
            processed = mod2_morph_erode(uploaded_image, params.get('kernel_size', 5))
        elif filter_name == 'open':
            processed = mod2_morph_open(uploaded_image, params.get('kernel_size', 5))
        elif filter_name == 'close':
            processed = mod2_morph_close(uploaded_image, params.get('kernel_size', 5))
        
        # Student 3 filters
        elif filter_name == 'translate':
            processed = mod3_transform_translate(uploaded_image, 
                                                params.get('tx', 50), 
                                                params.get('ty', 50))
        elif filter_name == 'scale':
            processed = mod3_transform_scale(uploaded_image, 
                                            params.get('sx', 1.5), 
                                            params.get('sy', 1.5))
        elif filter_name == 'rotate':
            processed = mod3_transform_rotate(uploaded_image, params.get('angle', 45))
        elif filter_name == 'flip_horizontal':
            processed = mod3_transform_flip(uploaded_image, 'horizontal')
        elif filter_name == 'flip_vertical':
            processed = mod3_transform_flip(uploaded_image, 'vertical')
        elif filter_name == 'flip_both':
            processed = mod3_transform_flip(uploaded_image, 'both')
        else:
            return jsonify({'success': False, 'error': 'Unknown filter'})
        
        # Store processed image for detection
        processed_image = processed.copy()
        
        # Return both original and processed
        original_encoded = encode_image(uploaded_image)
        processed_encoded = encode_image(processed)
        
        return jsonify({
            'success': True,
            'original': original_encoded,
            'processed': processed_encoded
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/detect_objects', methods=['POST'])
@limiter.limit("20 per minute")
def detect_objects_route():
    global uploaded_image, processed_image
    
    try:
        data = request.json
        conf_threshold = data.get('confidence', 0.25)
        use_processed = data.get('use_processed', False)
        
        # Determine which image to use for detection
        if use_processed and processed_image is not None:
            img_to_detect = processed_image
        elif uploaded_image is not None:
            img_to_detect = uploaded_image
        else:
            return jsonify({'success': False, 'error': 'No image available for detection'})
        
        # Run YOLO detection
        processed, count = detect_objects(img_to_detect, conf_threshold)
        
        # Return detection results
        original_encoded = encode_image(uploaded_image)
        processed_encoded = encode_image(processed)
        
        return jsonify({
            'success': True,
            'original': original_encoded,
            'processed': processed_encoded,
            'object_count': count
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("\n" + "="*60)
    print("  AI VISION STUDIO - ACADEMIC VERSION")
    print("  Student 1: Image Enhancement")
    print("  Student 2: Segmentation & Edge Detection")
    print("  Student 3: Geometric Transformations")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
