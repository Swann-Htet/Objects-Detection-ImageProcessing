"""
Academic Image Processing Application
============================================================
Student 1: AUNG MYINT MYAT - Image Enhancement (Histogram & Filtering)
Student 2: SWAN HTET - Segmentation & Edge Detection  
Student 3: ARKAR PYAE PHYO - Geometric Transformations
"""

from flask import Flask, render_template, request, jsonify
import cv2
import numpy as np
from ultralytics import YOLO
import base64
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from scipy import ndimage
from skimage import feature, measure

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
processed_image = None
reference_image = None  # For histogram matching and registration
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
# Image Enhancement - ENHANCED with Histogram Matching & Adjustable Controls
# ============================================================================

def mod1_hist_equalize(input_img):
    """Histogram Equalization"""
    if len(input_img.shape) == 3:
        yuv = cv2.cvtColor(input_img, cv2.COLOR_BGR2YUV)
        yuv[:,:,0] = cv2.equalizeHist(yuv[:,:,0])
        return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)
    else:
        return cv2.equalizeHist(input_img)

def mod1_hist_match(input_img, reference_img):
    """Histogram Matching - Match histogram of input to reference"""
    if reference_img is None:
        return input_img
    
    # Convert both to LAB color space
    input_lab = cv2.cvtColor(input_img, cv2.COLOR_BGR2LAB)
    ref_lab = cv2.cvtColor(reference_img, cv2.COLOR_BGR2LAB)
    
    # Match each channel
    matched = np.zeros_like(input_lab)
    for i in range(3):
        matched[:,:,i] = match_histograms_channel(input_lab[:,:,i], ref_lab[:,:,i])
    
    # Convert back to BGR
    return cv2.cvtColor(matched, cv2.COLOR_LAB2BGR)

def match_histograms_channel(source, template):
    """Match histogram of one channel"""
    oldshape = source.shape
    source = source.ravel()
    template = template.ravel()
    
    # Get cumulative distribution functions
    s_values, bin_idx, s_counts = np.unique(source, return_inverse=True, return_counts=True)
    t_values, t_counts = np.unique(template, return_counts=True)
    
    s_quantiles = np.cumsum(s_counts).astype(np.float64)
    s_quantiles /= s_quantiles[-1]
    t_quantiles = np.cumsum(t_counts).astype(np.float64)
    t_quantiles /= t_quantiles[-1]
    
    # Interpolate
    interp_t_values = np.interp(s_quantiles, t_quantiles, t_values)
    
    return interp_t_values[bin_idx].reshape(oldshape)

def mod1_adjust_brightness_contrast(input_img, brightness=0, contrast=0):
    """
    Adjust Brightness and Contrast using Gray-Level Transformations
    brightness: -100 to 100
    contrast: -100 to 100
    """
    # Convert brightness/contrast from -100,100 to appropriate ranges
    alpha = 1.0 + (contrast / 100.0)  # Contrast: 0.0 to 2.0
    beta = brightness * 2.55  # Brightness: -255 to 255
    
    # Apply transformation: g(x,y) = α * f(x,y) + β
    adjusted = cv2.convertScaleAbs(input_img, alpha=alpha, beta=beta)
    return adjusted

def mod1_gray_level_transform(input_img, transform_type='log', gamma=1.0):
    """
    Gray-Level Transformations
    - log: Logarithmic transformation
    - gamma: Gamma/Power-law transformation
    - negative: Image negative
    """
    if transform_type == 'log':
        # Log transformation: s = c * log(1 + r)
        c = 255 / np.log(1 + np.max(input_img))
        log_transformed = c * np.log(1 + input_img.astype(np.float32))
        return np.uint8(log_transformed)
    
    elif transform_type == 'gamma':
        # Gamma transformation: s = c * r^gamma
        normalized = input_img / 255.0
        gamma_corrected = np.power(normalized, gamma)
        return np.uint8(gamma_corrected * 255)
    
    elif transform_type == 'negative':
        # Negative: s = L - 1 - r
        return 255 - input_img
    
    return input_img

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
    
    if len(input_img.shape) == 3:
        result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
    
    return result

# ============================================================================
# ========================== STUDENT 2: SWAN HTET ============================
# ============================================================================
# Segmentation & Edge Detection - ENHANCED with Comparison, Region Growing, Color Seg
# ============================================================================

def mod2_edge_sobel(input_img, threshold=50):
    """
    Sobel Edge Detection
    Uses Sobel operator to compute image gradients in X and Y directions
    Magnitude = sqrt(Gx^2 + Gy^2)
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    # Compute gradients in X and Y directions
    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    
    # Compute gradient magnitude
    sobel = np.sqrt(sobelx**2 + sobely**2)
    sobel = np.uint8(np.clip(sobel / sobel.max() * 255, 0, 255))
    
    # Apply threshold
    _, edges = cv2.threshold(sobel, threshold, 255, cv2.THRESH_BINARY)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_edge_prewitt(input_img, threshold=50):
    """
    Prewitt Edge Detection
    Similar to Sobel but uses different kernel weights
    Good for detecting edges with less sensitivity to noise
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    # Prewitt kernels
    kernelx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float32)
    kernely = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]], dtype=np.float32)
    
    # Apply kernels
    prewittx = cv2.filter2D(gray, cv2.CV_64F, kernelx)
    prewitty = cv2.filter2D(gray, cv2.CV_64F, kernely)
    
    # Compute magnitude
    prewitt = np.sqrt(prewittx**2 + prewitty**2)
    prewitt = np.uint8(np.clip(prewitt / prewitt.max() * 255, 0, 255))
    
    # Apply threshold
    _, edges = cv2.threshold(prewitt, threshold, 255, cv2.THRESH_BINARY)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_edge_canny(input_img, low_thresh=50, high_thresh=150):
    """
    Canny Edge Detection
    Multi-stage algorithm:
    1. Gaussian blur to reduce noise
    2. Gradient calculation
    3. Non-maximum suppression
    4. Double threshold and edge tracking by hysteresis
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    edges = cv2.Canny(gray, low_thresh, high_thresh)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return edges

def mod2_edge_compare(input_img, threshold=50):
    """
    Compare Edge Detection Results - Returns individual results as separate images
    User can choose which method to use for further processing
    This demonstrates the differences between edge detection operators:
    - Sobel: Uses 3x3 kernels for gradient approximation
    - Prewitt: Similar to Sobel but with different weights
    - Canny: Multi-stage algorithm with non-maximum suppression
    
    Returns dictionary with 3 separate edge detection results
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    # Sobel Edge Detection
    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    sobel = np.sqrt(sobelx**2 + sobely**2)
    sobel = np.uint8(np.clip(sobel / sobel.max() * 255, 0, 255))
    _, sobel_edges = cv2.threshold(sobel, threshold, 255, cv2.THRESH_BINARY)
    
    # Prewitt Edge Detection
    kernelx = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=np.float32)
    kernely = np.array([[-1, -1, -1], [0, 0, 0], [1, 1, 1]], dtype=np.float32)
    prewittx = cv2.filter2D(gray, cv2.CV_64F, kernelx)
    prewitty = cv2.filter2D(gray, cv2.CV_64F, kernely)
    prewitt = np.sqrt(prewittx**2 + prewitty**2)
    prewitt = np.uint8(np.clip(prewitt / prewitt.max() * 255, 0, 255))
    _, prewitt_edges = cv2.threshold(prewitt, threshold, 255, cv2.THRESH_BINARY)
    
    # Canny Edge Detection
    canny_edges = cv2.Canny(gray, threshold, threshold * 2)
    
    # Convert to BGR for display (3 channels for consistency)
    if len(input_img.shape) == 3:
        sobel_bgr = cv2.cvtColor(sobel_edges, cv2.COLOR_GRAY2BGR)
        prewitt_bgr = cv2.cvtColor(prewitt_edges, cv2.COLOR_GRAY2BGR)
        canny_bgr = cv2.cvtColor(canny_edges, cv2.COLOR_GRAY2BGR)
    else:
        sobel_bgr = cv2.cvtColor(sobel_edges, cv2.COLOR_GRAY2BGR)
        prewitt_bgr = cv2.cvtColor(prewitt_edges, cv2.COLOR_GRAY2BGR)
        canny_bgr = cv2.cvtColor(canny_edges, cv2.COLOR_GRAY2BGR)
    
    # IMPORTANT: Return as dictionary with 3 SEPARATE images for modal display
    return {
        'sobel': sobel_bgr,
        'prewitt': prewitt_bgr,
        'canny': canny_bgr
    }

def mod2_segment_otsu(input_img):
    """Otsu's Thresholding"""
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
    return thresh

def mod2_region_growing(input_img, seed_point=None, threshold=10):
    """
    Region Growing Segmentation - NEW
    Simple region growing from seed point
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    # Default seed point to center if not provided
    if seed_point is None:
        seed_point = (gray.shape[1] // 2, gray.shape[0] // 2)
    
    # Initialize
    h, w = gray.shape
    segmented = np.zeros((h, w), dtype=np.uint8)
    visited = np.zeros((h, w), dtype=bool)
    
    # Seed value
    seed_val = gray[seed_point[1], seed_point[0]]
    
    # BFS-based region growing
    from collections import deque
    queue = deque([seed_point])
    visited[seed_point[1], seed_point[0]] = True
    
    while queue and len(queue) < 100000:  # Limit iterations
        x, y = queue.popleft()
        
        if abs(int(gray[y, x]) - int(seed_val)) <= threshold:
            segmented[y, x] = 255
            
            # Check 4-connected neighbors
            for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and not visited[ny, nx]:
                    visited[ny, nx] = True
                    queue.append((nx, ny))
    
    if len(input_img.shape) == 3:
        return cv2.cvtColor(segmented, cv2.COLOR_GRAY2BGR)
    return segmented

def mod2_color_segment_rgb(input_img, lower_bound=(0,0,100), upper_bound=(100,100,255)):
    """
    Color-based Segmentation in RGB - NEW
    """
    lower = np.array(lower_bound, dtype=np.uint8)
    upper = np.array(upper_bound, dtype=np.uint8)
    
    mask = cv2.inRange(input_img, lower, upper)
    result = cv2.bitwise_and(input_img, input_img, mask=mask)
    
    return result

def mod2_color_segment_hsv(input_img, lower_h=0, upper_h=180):
    """
    Color-based Segmentation in HSV - NEW
    """
    hsv = cv2.cvtColor(input_img, cv2.COLOR_BGR2HSV)
    
    lower = np.array([lower_h, 50, 50], dtype=np.uint8)
    upper = np.array([upper_h, 255, 255], dtype=np.uint8)
    
    mask = cv2.inRange(hsv, lower, upper)
    result = cv2.bitwise_and(input_img, input_img, mask=mask)
    
    return result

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

def mod2_shape_segment(input_img, min_area=500):
    """
    Shape-based Segmentation using Morphology - NEW
    Detects and segments objects based on shape properties
    """
    gray = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    
    # Apply Otsu thresholding
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Morphological operations to clean up
    kernel = np.ones((5,5), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    
    # Find contours
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Create result image
    result = input_img.copy()
    
    # Draw contours for shapes above minimum area
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area > min_area:
            # Get shape properties
            perimeter = cv2.arcLength(cnt, True)
            circularity = 4 * np.pi * area / (perimeter ** 2) if perimeter > 0 else 0
            
            # Color code based on circularity
            if circularity > 0.8:
                color = (0, 255, 0)  # Green for circles
            elif circularity > 0.6:
                color = (0, 255, 255)  # Yellow for ellipses
            else:
                color = (255, 0, 0)  # Blue for other shapes
            
            cv2.drawContours(result, [cnt], -1, color, 2)
    
    return result

# ============================================================================
# ===================== STUDENT 3: ARKAR PYAE PHYO ===========================
# ============================================================================
# Geometric Transformations - ENHANCED with Interpolation & Registration
# ============================================================================

def mod3_transform_translate(input_img, tx=50, ty=30, interpolation='bilinear'):
    """
    Translation (Shift) Transformation
    Moves image by tx pixels horizontally and ty pixels vertically
    Uses reverse mapping for proper pixel assignment
    """
    rows, cols = input_img.shape[:2]
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    
    # Map interpolation name to OpenCV constant
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    return cv2.warpAffine(input_img, M, (cols, rows), flags=interp_method)

def mod3_transform_scale(input_img, scale_x=1.5, scale_y=1.5, interpolation='bilinear'):
    """
    Scaling (Zoom) Transformation
    Enlarges or shrinks image by scale factors
    Uses reverse mapping with selected interpolation method
    """
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    return cv2.resize(input_img, None, fx=scale_x, fy=scale_y, interpolation=interp_method)

def mod3_transform_rotate(input_img, angle=45, interpolation='bilinear'):
    """
    Rotation Transformation
    Rotates image around its center by specified angle (degrees)
    Uses reverse mapping for pixel assignment
    """
    rows, cols = input_img.shape[:2]
    center = (cols // 2, rows // 2)
    
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(input_img, M, (cols, rows), flags=interp_method)

def mod3_affine_transform(input_img, pts1=None, pts2=None, interpolation='bilinear'):
    """
    Affine Transformation
    Maps three points from source to destination
    Preserves parallel lines but not necessarily distances/angles
    """
    rows, cols = input_img.shape[:2]
    
    # Default points if not provided
    if pts1 is None:
        pts1 = np.float32([[50, 50], [200, 50], [50, 200]])
    if pts2 is None:
        pts2 = np.float32([[10, 100], [200, 50], [100, 250]])
    
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    M = cv2.getAffineTransform(pts1, pts2)
    return cv2.warpAffine(input_img, M, (cols, rows), flags=interp_method)

def mod3_perspective_transform(input_img, pts1=None, pts2=None, interpolation='bilinear'):
    """
    Perspective Transformation
    Maps four points from source to destination
    Simulates 3D rotation/viewing angle change
    """
    rows, cols = input_img.shape[:2]
    
    # Default points if not provided
    if pts1 is None:
        pts1 = np.float32([[0, 0], [cols-1, 0], [0, rows-1], [cols-1, rows-1]])
    if pts2 is None:
        # Create trapezoid effect
        offset = int(cols * 0.2)
        pts2 = np.float32([[offset, 0], [cols-1-offset, 0], [0, rows-1], [cols-1, rows-1]])
    
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    M = cv2.getPerspectiveTransform(pts1, pts2)
    return cv2.warpPerspective(input_img, M, (cols, rows), flags=interp_method)

def mod3_interpolation_compare(input_img, scale=2.0):
    """
    Compare Different Interpolation Methods
    Shows difference between nearest-neighbor, bilinear, and bicubic
    Returns dictionary with 3 results for modal display
    """
    # Nearest-neighbor interpolation (fastest, blocky)
    nearest = cv2.resize(input_img, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    
    # Bilinear interpolation (smooth, balanced)
    bilinear = cv2.resize(input_img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    
    # Bicubic interpolation (smoothest, best quality)
    bicubic = cv2.resize(input_img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    
    return {
        'nearest': nearest,
        'bilinear': bilinear,
        'bicubic': bicubic
    }

def mod3_forward_mapping_demo(input_img, angle=15):
    """
    Forward Mapping Demonstration (for educational purposes)
    Shows the problem with forward mapping - creates holes in output
    This demonstrates why reverse mapping is preferred
    """
    rows, cols = input_img.shape[:2]
    output = np.zeros_like(input_img)
    
    # Calculate rotation matrix
    center_x, center_y = cols // 2, rows // 2
    angle_rad = np.deg2rad(angle)
    cos_a, sin_a = np.cos(angle_rad), np.sin(angle_rad)
    
    # Forward mapping - map each source pixel to destination
    for y in range(rows):
        for x in range(cols):
            # Translate to origin
            x_centered = x - center_x
            y_centered = y - center_y
            
            # Rotate
            x_new = int(x_centered * cos_a - y_centered * sin_a + center_x)
            y_new = int(x_centered * sin_a + y_centered * cos_a + center_y)
            
            # Copy pixel if within bounds
            if 0 <= x_new < cols and 0 <= y_new < rows:
                output[y_new, x_new] = input_img[y, x]
    
    return output

def mod3_reverse_mapping_demo(input_img, angle=15):
    """
    Reverse Mapping Demonstration (proper method)
    Maps each destination pixel back to source - no holes
    This is the standard approach used in image processing
    """
    rows, cols = input_img.shape[:2]
    output = np.zeros_like(input_img)
    
    # Calculate rotation matrix
    center_x, center_y = cols // 2, rows // 2
    angle_rad = np.deg2rad(angle)
    cos_a, sin_a = np.cos(angle_rad), np.sin(angle_rad)
    
    # Reverse mapping - for each destination pixel, find source
    for y_dst in range(rows):
        for x_dst in range(cols):
            # Translate to origin
            x_centered = x_dst - center_x
            y_centered = y_dst - center_y
            
            # Reverse rotate
            x_src = int(x_centered * cos_a + y_centered * sin_a + center_x)
            y_src = int(-x_centered * sin_a + y_centered * cos_a + center_y)
            
            # Copy pixel if source is within bounds
            if 0 <= x_src < cols and 0 <= y_src < rows:
                output[y_dst, x_dst] = input_img[y_src, x_src]
    
    return output

def mod3_radial_distortion_correct(input_img, k1=-0.3, k2=0.1):
    """
    Radial Distortion Correction
    Corrects barrel/pincushion distortion using distortion coefficients
    k1, k2: radial distortion coefficients
    - Negative k1: barrel distortion (fish-eye effect)
    - Positive k1: pincushion distortion
    """
    rows, cols = input_img.shape[:2]
    
    # Camera matrix (assume image center as principal point)
    camera_matrix = np.array([
        [cols, 0, cols/2],
        [0, rows, rows/2],
        [0, 0, 1]
    ], dtype=np.float32)
    
    # Distortion coefficients [k1, k2, p1, p2, k3]
    dist_coeffs = np.array([k1, k2, 0, 0, 0], dtype=np.float32)
    
    # Undistort image
    undistorted = cv2.undistort(input_img, camera_matrix, dist_coeffs)
    
    return undistorted

def mod3_image_registration(input_img, reference_img, method='orb'):
    """
    Image Registration - Align input image to reference image
    Uses feature matching to find transformation
    Methods: 'orb' (fast) or 'sift' (accurate, if available)
    """
    if reference_img is None:
        return input_img
    
    # Resize reference to match input size
    reference_img = cv2.resize(reference_img, (input_img.shape[1], input_img.shape[0]))
    
    # Convert to grayscale
    gray1 = cv2.cvtColor(input_img, cv2.COLOR_BGR2GRAY) if len(input_img.shape) == 3 else input_img
    gray2 = cv2.cvtColor(reference_img, cv2.COLOR_BGR2GRAY) if len(reference_img.shape) == 3 else reference_img
    
    try:
        if method == 'sift':
            # Try SIFT (better quality but may not be available)
            detector = cv2.SIFT_create()
        else:
            # ORB (fast and free)
            detector = cv2.ORB_create(nfeatures=5000)
        
        # Detect keypoints and compute descriptors
        kp1, des1 = detector.detectAndCompute(gray1, None)
        kp2, des2 = detector.detectAndCompute(gray2, None)
        
        if des1 is None or des2 is None or len(kp1) < 4 or len(kp2) < 4:
            return input_img
        
        # Match features
        if method == 'sift':
            # FLANN matcher for SIFT
            FLANN_INDEX_KDTREE = 1
            index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
            search_params = dict(checks=50)
            matcher = cv2.FlannBasedMatcher(index_params, search_params)
            matches = matcher.knnMatch(des1, des2, k=2)
            
            # Lowe's ratio test
            good_matches = []
            for m_n in matches:
                if len(m_n) == 2:
                    m, n = m_n
                    if m.distance < 0.7 * n.distance:
                        good_matches.append(m)
        else:
            # BFMatcher for ORB
            matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = matcher.match(des1, des2)
            good_matches = sorted(matches, key=lambda x: x.distance)[:100]
        
        if len(good_matches) < 4:
            return input_img
        
        # Extract matched keypoints
        src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
        
        # Find homography
        M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
        
        if M is None:
            return input_img
        
        # Warp image
        rows, cols = reference_img.shape[:2]
        aligned = cv2.warpPerspective(input_img, M, (cols, rows))
        
        return aligned
    
    except Exception as e:
        print(f"Registration error: {e}")
        return input_img

def mod3_shear_transform(input_img, shear_x=0.2, shear_y=0.0, interpolation='bilinear'):
    """
    Shear Transformation
    Slants the image along X or Y axis
    """
    rows, cols = input_img.shape[:2]
    
    # Shear matrix
    M = np.float32([[1, shear_x, 0], [shear_y, 1, 0]])
    
    interp_map = {
        'nearest': cv2.INTER_NEAREST,
        'bilinear': cv2.INTER_LINEAR,
        'bicubic': cv2.INTER_CUBIC
    }
    interp_method = interp_map.get(interpolation, cv2.INTER_LINEAR)
    
    # Calculate new dimensions to prevent clipping
    new_cols = int(cols + abs(shear_x * rows))
    new_rows = int(rows + abs(shear_y * cols))
    
    return cv2.warpAffine(input_img, M, (new_cols, new_rows), flags=interp_method)

def mod3_transform_flip(input_img, direction='horizontal'):
    """Flip Image (Reflection Transformation)"""
    if direction == 'horizontal':
        return cv2.flip(input_img, 1)
    elif direction == 'vertical':
        return cv2.flip(input_img, 0)
    elif direction == 'both':
        return cv2.flip(input_img, -1)
    else:
        return input_img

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
    return render_template('index_academic.html')

@app.route('/upload_image', methods=['POST'])
@limiter.limit("20 per minute")
def upload_image():
    global uploaded_image, processed_image
    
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
        
        # Reset processed image
        processed_image = None
        
        # Return original image
        img_encoded = encode_image(uploaded_image)
        return jsonify({
            'success': True,
            'original': img_encoded,
            'processed': img_encoded
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/upload_reference', methods=['POST'])
@limiter.limit("20 per minute")
def upload_reference():
    """Upload reference image for histogram matching or registration"""
    global reference_image
    
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No image provided'})
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'})
    
    try:
        file_bytes = np.frombuffer(file.read(), np.uint8)
        reference_image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        if reference_image is None:
            return jsonify({'success': False, 'error': 'Invalid image file'})
        
        # Resize to match uploaded image size if needed
        if uploaded_image is not None:
            reference_image = cv2.resize(reference_image, 
                                        (uploaded_image.shape[1], uploaded_image.shape[0]))
        
        return jsonify({'success': True, 'message': 'Reference image uploaded'})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/apply_filter', methods=['POST'])
@limiter.limit("60 per minute")
def apply_filter():
    global uploaded_image, processed_image, reference_image
    
    if uploaded_image is None:
        return jsonify({'success': False, 'error': 'No image uploaded'})
    
    try:
        data = request.json
        filter_name = data.get('filter')
        params = data.get('params', {})
        
        # Student 1 Filters - ENHANCED
        if filter_name == 'hist_equalize':
            processed = mod1_hist_equalize(uploaded_image)
        elif filter_name == 'hist_match':
            processed = mod1_hist_match(uploaded_image, reference_image)
        elif filter_name == 'adjust_brightness_contrast':
            processed = mod1_adjust_brightness_contrast(
                uploaded_image,
                params.get('brightness', 0),
                params.get('contrast', 0)
            )
        elif filter_name == 'gray_transform':
            processed = mod1_gray_level_transform(
                uploaded_image,
                params.get('type', 'log'),
                params.get('gamma', 1.0)
            )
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
        
        # Student 2 Filters - ENHANCED
        elif filter_name == 'sobel':
            processed = mod2_edge_sobel(uploaded_image, params.get('threshold', 50))
        elif filter_name == 'prewitt':
            processed = mod2_edge_prewitt(uploaded_image, params.get('threshold', 50))
        elif filter_name == 'canny':
            processed = mod2_edge_canny(uploaded_image, 
                                       params.get('low', 50), 
                                       params.get('high', 150))
        elif filter_name == 'edge_compare':
            # Return all three edge detection results separately
            results = mod2_edge_compare(uploaded_image, params.get('threshold', 50))
            
            # Encode all three images
            original_encoded = encode_image(uploaded_image)
            sobel_encoded = encode_image(results['sobel'])
            prewitt_encoded = encode_image(results['prewitt'])
            canny_encoded = encode_image(results['canny'])
            
            return jsonify({
                'success': True,
                'original': original_encoded,
                'compare_mode': True,
                'sobel': sobel_encoded,
                'prewitt': prewitt_encoded,
                'canny': canny_encoded
            })
        elif filter_name == 'otsu':
            processed = mod2_segment_otsu(uploaded_image)
        elif filter_name == 'region_growing':
            processed = mod2_region_growing(uploaded_image, 
                                           params.get('seed', None),
                                           params.get('threshold', 10))
        elif filter_name == 'color_segment_rgb':
            processed = mod2_color_segment_rgb(uploaded_image,
                                              params.get('lower', (0,0,100)),
                                              params.get('upper', (100,100,255)))
        elif filter_name == 'color_segment_hsv':
            processed = mod2_color_segment_hsv(uploaded_image,
                                              params.get('lower_h', 0),
                                              params.get('upper_h', 180))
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
        elif filter_name == 'shape_segment':
            processed = mod2_shape_segment(uploaded_image, params.get('min_area', 500))
        
        # Student 3 Filters - ENHANCED
        elif filter_name == 'translate':
            processed = mod3_transform_translate(uploaded_image, 
                                                params.get('tx', 50), 
                                                params.get('ty', 30),
                                                params.get('interpolation', 'bilinear'))
        elif filter_name == 'scale':
            processed = mod3_transform_scale(uploaded_image, 
                                            params.get('scale_x', 1.5),
                                            params.get('scale_y', 1.5),
                                            params.get('interpolation', 'bilinear'))
        elif filter_name == 'rotate':
            processed = mod3_transform_rotate(uploaded_image, 
                                             params.get('angle', 45),
                                             params.get('interpolation', 'bilinear'))
        elif filter_name == 'affine':
            processed = mod3_affine_transform(uploaded_image,
                                             params.get('pts1', None),
                                             params.get('pts2', None),
                                             params.get('interpolation', 'bilinear'))
        elif filter_name == 'perspective':
            processed = mod3_perspective_transform(uploaded_image,
                                                  params.get('pts1', None),
                                                  params.get('pts2', None),
                                                  params.get('interpolation', 'bilinear'))
        elif filter_name == 'shear':
            processed = mod3_shear_transform(uploaded_image,
                                            params.get('shear_x', 0.2),
                                            params.get('shear_y', 0.0),
                                            params.get('interpolation', 'bilinear'))
        elif filter_name == 'interpolation_compare':
            # Return all three interpolation results separately
            results = mod3_interpolation_compare(uploaded_image, params.get('scale', 2.0))
            
            # Encode all three images
            original_encoded = encode_image(uploaded_image)
            nearest_encoded = encode_image(results['nearest'])
            bilinear_encoded = encode_image(results['bilinear'])
            bicubic_encoded = encode_image(results['bicubic'])
            
            return jsonify({
                'success': True,
                'original': original_encoded,
                'compare_mode': True,
                'comparison_type': 'interpolation',
                'nearest': nearest_encoded,
                'bilinear': bilinear_encoded,
                'bicubic': bicubic_encoded
            })
        elif filter_name == 'forward_mapping':
            processed = mod3_forward_mapping_demo(uploaded_image, params.get('angle', 15))
        elif filter_name == 'reverse_mapping':
            processed = mod3_reverse_mapping_demo(uploaded_image, params.get('angle', 15))
        elif filter_name == 'mapping_compare':
            # Compare forward vs reverse mapping
            forward = mod3_forward_mapping_demo(uploaded_image, params.get('angle', 15))
            reverse = mod3_reverse_mapping_demo(uploaded_image, params.get('angle', 15))
            proper = mod3_transform_rotate(uploaded_image, params.get('angle', 15), 'bilinear')
            
            original_encoded = encode_image(uploaded_image)
            forward_encoded = encode_image(forward)
            reverse_encoded = encode_image(reverse)
            proper_encoded = encode_image(proper)
            
            return jsonify({
                'success': True,
                'original': original_encoded,
                'compare_mode': True,
                'comparison_type': 'mapping',
                'forward': forward_encoded,
                'reverse': reverse_encoded,
                'proper': proper_encoded
            })
        elif filter_name == 'radial_distortion':
            processed = mod3_radial_distortion_correct(uploaded_image,
                                                      params.get('k1', -0.3),
                                                      params.get('k2', 0.1))
        elif filter_name == 'image_registration':
            processed = mod3_image_registration(uploaded_image, 
                                               reference_image,
                                               params.get('method', 'orb'))
        elif filter_name == 'flip_horizontal':
            processed = mod3_transform_flip(uploaded_image, 'horizontal')
        elif filter_name == 'flip_vertical':
            processed = mod3_transform_flip(uploaded_image, 'vertical')
        elif filter_name == 'flip_both':
            processed = mod3_transform_flip(uploaded_image, 'both')
        else:
            return jsonify({'success': False, 'error': 'Unknown filter'})
        
        # Store processed image
        processed_image = processed.copy()
        
        # Return both images
        original_encoded = encode_image(uploaded_image)
        processed_encoded = encode_image(processed)
        
        return jsonify({
            'success': True,
            'original': original_encoded,
            'processed': processed_encoded
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/detect_objects', methods=['POST'])
@limiter.limit("20 per minute")
def detect_objects_route():
    global uploaded_image, processed_image
    
    try:
        data = request.json
        conf_threshold = data.get('confidence', 0.25)
        
        # Use processed image if available, otherwise use uploaded
        if processed_image is not None:
            img_to_detect = processed_image
        elif uploaded_image is not None:
            img_to_detect = uploaded_image
        else:
            return jsonify({'success': False, 'error': 'No image available'})
        
        # Run detection
        processed, count = detect_objects(img_to_detect, conf_threshold)
        
        # Return results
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

@app.route('/compare_detections', methods=['POST'])
@limiter.limit("30 per minute")
def compare_detections():
    """Compare object detection with 3 different confidence levels"""
    global processed_image, uploaded_image
    
    try:
        data = request.json
        confidence_levels = data.get('confidence_levels', [0.15, 0.40, 0.65])
        
        # Use processed image if available, otherwise use uploaded
        if processed_image is not None:
            img_to_detect = processed_image
        elif uploaded_image is not None:
            img_to_detect = uploaded_image
        else:
            return jsonify({'success': False, 'error': 'No image available'})
        
        # Run detection with 3 different confidence levels
        low_img, low_count = detect_objects(img_to_detect, confidence_levels[0])
        med_img, med_count = detect_objects(img_to_detect, confidence_levels[1])
        high_img, high_count = detect_objects(img_to_detect, confidence_levels[2])
        
        # Encode all three results
        low_encoded = encode_image(low_img)
        med_encoded = encode_image(med_img)
        high_encoded = encode_image(high_img)
        
        return jsonify({
            'success': True,
            'results': {
                'low': {
                    'image': low_encoded,
                    'count': low_count,
                    'confidence': confidence_levels[0],
                    'details': 'Low confidence detects more objects but may include false positives.'
                },
                'medium': {
                    'image': med_encoded,
                    'count': med_count,
                    'confidence': confidence_levels[1],
                    'details': 'Medium confidence provides balanced results.'
                },
                'high': {
                    'image': high_encoded,
                    'count': high_count,
                    'confidence': confidence_levels[2],
                    'details': 'High confidence shows only highly confident detections.'
                }
            }
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/select_edge_result', methods=['POST'])
@limiter.limit("60 per minute")
def select_edge_result():
    """Select which edge detection result to use for further processing"""
    global processed_image
    
    try:
        data = request.json
        selected = data.get('selected')  # 'sobel', 'prewitt', or 'canny'
        threshold = data.get('threshold', 50)
        
        if uploaded_image is None:
            return jsonify({'success': False, 'error': 'No image uploaded'})
        
        # Generate the selected edge detection result
        if selected == 'sobel':
            processed_image = mod2_edge_sobel(uploaded_image, threshold)
        elif selected == 'prewitt':
            processed_image = mod2_edge_prewitt(uploaded_image, threshold)
        elif selected == 'canny':
            processed_image = mod2_edge_canny(uploaded_image, threshold, threshold * 2)
        else:
            return jsonify({'success': False, 'error': 'Invalid selection'})
        
        # Return the selected result
        original_encoded = encode_image(uploaded_image)
        processed_encoded = encode_image(processed_image)
        
        return jsonify({
            'success': True,
            'original': original_encoded,
            'processed': processed_encoded,
            'selected_method': selected
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("\n" + "="*80)
    print("  IMAGE PROCESSING APPLICATION - ACADEMIC VERSION")
    print("="*80)
    print("\n  Student 1: AUNG MYINT MYAT - Image Enhancement")
    print("    ✓ Histogram Equalization & Matching")
    print("    ✓ Adjustable Brightness/Contrast")
    print("    ✓ Spatial & Frequency Domain Filters")
    print("\n  Student 2: SWAN HTET - Segmentation & Edge Detection")
    print("    ✓ Edge Detection Methods with Comparison")
    print("    ✓ Region Growing & Color Segmentation")
    print("    ✓ Morphological Operations")
    print("\n  Student 3: ARKAR PYAE PHYO - Geometric Transformations")
    print("    ✓ Translation, Scaling, Rotation with Interpolation")
    print("    ✓ Affine & Perspective Transformations")
    print("    ✓ Forward vs Reverse Mapping Demonstration")
    print("    ✓ Interpolation Methods (Nearest, Bilinear, Bicubic)")
    print("    ✓ Radial Distortion Correction")
    print("    ✓ Image Registration (Feature Matching)")
    print("\n" + "="*80 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
