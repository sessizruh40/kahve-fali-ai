import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Image,
  ScrollView,
  ActivityIndicator,
  Alert,
  Platform,
  Animated,
  Share,
} from 'react-native';
import { SafeAreaView, useSafeAreaInsets } from 'react-native-safe-area-context';
import * as ImagePicker from 'expo-image-picker';
import * as ImageManipulator from 'expo-image-manipulator';
import { Ionicons } from '@expo/vector-icons';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

// Validation states
type ValidationState = 'idle' | 'validating' | 'valid' | 'invalid';

export default function FortuneScreen() {
  const insets = useSafeAreaInsets();
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [fortuneResult, setFortuneResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [validationState, setValidationState] = useState<ValidationState>('idle');
  const [validationMessage, setValidationMessage] = useState<string | null>(null);
  
  // Animasyon değerleri
  const spinValue = useState(new Animated.Value(0))[0];
  const pulseValue = useState(new Animated.Value(1))[0];

  // Fal bakılırken animasyon
  useEffect(() => {
    if (loading || validationState === 'validating') {
      // Dönme animasyonu
      Animated.loop(
        Animated.timing(spinValue, {
          toValue: 1,
          duration: 2000,
          useNativeDriver: true,
        })
      ).start();

      // Pulse animasyonu
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulseValue, {
            toValue: 1.2,
            duration: 800,
            useNativeDriver: true,
          }),
          Animated.timing(pulseValue, {
            toValue: 1,
            duration: 800,
            useNativeDriver: true,
          }),
        ])
      ).start();
    } else {
      spinValue.setValue(0);
      pulseValue.setValue(1);
    }
  }, [loading, validationState]);

  const spin = spinValue.interpolate({
    inputRange: [0, 1],
    outputRange: ['0deg', '360deg'],
  });

  // Image processing - resize and optimize
  const processImage = async (uri: string): Promise<string> => {
    try {
      // Resize to max 1200px width, maintain aspect ratio
      const manipResult = await ImageManipulator.manipulateAsync(
        uri,
        [{ resize: { width: 1200 } }],
        { 
          compress: 0.7, 
          format: ImageManipulator.SaveFormat.JPEG,
          base64: true 
        }
      );

      if (!manipResult.base64) {
        throw new Error('Base64 conversion failed');
      }

      return manipResult.base64;
    } catch (error) {
      console.error('Image processing error:', error);
      throw error;
    }
  };

  // Kamera izni iste
  const requestCameraPermission = async () => {
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('İzin Gerekli', 'Kamera kullanmak için izin vermelisiniz.');
      return false;
    }
    return true;
  };

  // Galeri izni iste
  const requestGalleryPermission = async () => {
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('İzin Gerekli', 'Galeriye erişmek için izin vermelisiniz.');
      return false;
    }
    return true;
  };

  // Kameradan fotoğraf çek
  const takePhoto = async () => {
    const hasPermission = await requestCameraPermission();
    if (!hasPermission) return;

    try {
      const result = await ImagePicker.launchCameraAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: false,
        quality: 0.8,
      });

      if (!result.canceled && result.assets[0].uri) {
        // Process image (resize & optimize)
        const processedBase64 = await processImage(result.assets[0].uri);
        setSelectedImage(processedBase64);
        setFortuneResult(null);
        setValidationState('idle');
        setValidationMessage(null);
      }
    } catch (error) {
      console.error('Camera error:', error);
      Alert.alert('Hata', 'Fotoğraf çekilirken bir hata oluştu.');
    }
  };

  // Galeriden fotoğraf seç
  const pickImage = async () => {
    const hasPermission = await requestGalleryPermission();
    if (!hasPermission) return;

    try {
      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: false,
        quality: 0.8,
      });

      if (!result.canceled && result.assets[0].uri) {
        // Process image (resize & optimize)
        const processedBase64 = await processImage(result.assets[0].uri);
        setSelectedImage(processedBase64);
        setFortuneResult(null);
        setValidationState('idle');
        setValidationMessage(null);
      }
    } catch (error) {
      console.error('Image picker error:', error);
      Alert.alert('Hata', 'Fotoğraf seçilirken bir hata oluştu.');
    }
  };

  // Fal baktır
  const analyzeFortune = async () => {
    if (!selectedImage) {
      Alert.alert('Uyarı', 'Lütfen önce bir fotoğraf seçin veya çekin.');
      return;
    }

    setLoading(true);
    setValidationState('validating');
    setValidationMessage(null);
    
    try {
      const response = await fetch(`${BACKEND_URL}/api/fortune`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          image_base64: selectedImage,
        }),
      });

      if (!response.ok) {
        // Response'u text olarak al (JSON olmayabilir)
        const responseText = await response.text();
        let errorMessage = 'Fal bakılırken bir sorun oluştu';
        
        try {
          const errorData = JSON.parse(responseText);
          errorMessage = errorData.detail || errorMessage;
        } catch {
          // JSON değilse text mesajı kullan
          if (responseText.includes('<!DOCTYPE') || responseText.includes('<html')) {
            errorMessage = 'Sunucu hatası oluştu. Lütfen birkaç saniye sonra tekrar deneyin.';
          } else if (responseText) {
            errorMessage = responseText.substring(0, 100);
          }
        }
        
        // Check if this is a validation error (400 status)
        if (response.status === 400) {
          setValidationState('invalid');
          setValidationMessage(errorMessage);
          setLoading(false);
          return;
        }
        
        throw new Error(errorMessage);
      }

      setValidationState('valid');
      const responseText = await response.text();
      let data;
      
      try {
        data = JSON.parse(responseText);
      } catch (parseError) {
        console.error('JSON parse error:', responseText.substring(0, 200));
        throw new Error('Fal yorumu oluşturuldu ama format hatası var. Lütfen tekrar deneyin.');
      }
      
      setFortuneResult(data);
    } catch (error: any) {
      console.error('Fortune analysis error:', error);
      
      // Kullanıcı dostu hata mesajı
      let userMessage = 'Bir hata oluştu. Lütfen tekrar deneyin.';
      
      if (error.message) {
        userMessage = error.message;
      } else if (error.toString().includes('Network')) {
        userMessage = 'İnternet bağlantınızı kontrol edin ve tekrar deneyin.';
      } else if (error.toString().includes('timeout')) {
        userMessage = 'İşlem zaman aşımına uğradı. Lütfen tekrar deneyin.';
      }
      
      Alert.alert(
        'Fal Bakılamadı', 
        userMessage,
        [
          { text: 'Tamam', style: 'default' }
        ]
      );
    } finally {
      setLoading(false);
    }
  };

  // Paylaş
  const shareContent = async (platform?: string) => {
    if (!fortuneResult) return;

    try {
      const shareText = `🔮 Kahve Falı AI ile Falım\n\n${fortuneResult.fortune_text}\n\n📱 Kahve Falı AI ile sen de falına bak!`;

      // React Native'in Share API'sini kullan (cross-platform)
      await Share.share({
        message: shareText,
        title: 'Kahve Falım',
      });
    } catch (error: any) {
      if (error.message !== 'User did not share') {
        console.error('Share error:', error);
        Alert.alert('Hata', 'Paylaşım sırasında bir hata oluştu.');
      }
    }
  };

  // Yeni fal için sıfırla
  const resetFortune = () => {
    setSelectedImage(null);
    setFortuneResult(null);
    setValidationState('idle');
    setValidationMessage(null);
  };

  // Bottom padding for Android safe area
  const bottomPadding = Math.max(insets.bottom, 20);

  return (
    <SafeAreaView style={styles.container} edges={['top', 'left', 'right']}>
      <ScrollView 
        contentContainerStyle={[
          styles.scrollContent,
          { paddingBottom: bottomPadding + 20 }
        ]}
        showsVerticalScrollIndicator={false}
      >
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="cafe" size={40} color="#8B4513" />
          <Text style={styles.headerTitle}>Kahve Falı AI</Text>
        </View>

        {/* Görsel doğrulama hatası */}
        {validationState === 'invalid' && validationMessage && (
          <View style={styles.validationErrorContainer}>
            <Ionicons name="warning" size={48} color="#FF6B6B" />
            <Text style={styles.validationErrorTitle}>Görsel Uygun Değil</Text>
            <Text style={styles.validationErrorText}>{validationMessage}</Text>
            <TouchableOpacity 
              style={styles.tryAgainButton}
              onPress={resetFortune}
            >
              <Ionicons name="refresh" size={20} color="#FFF" />
              <Text style={styles.tryAgainButtonText}>Farklı Fotoğraf Dene</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Görsel doğrulanıyor animasyonu */}
        {validationState === 'validating' && (
          <View style={styles.loadingContainer}>
            <Animated.View
              style={{
                transform: [{ rotate: spin }, { scale: pulseValue }],
              }}
            >
              <Ionicons name="search" size={60} color="#8B4513" />
            </Animated.View>
            <Text style={styles.loadingText}>Görsel kontrol ediliyor...</Text>
            <Text style={styles.loadingSubtext}>Kahve fincanı doğrulanıyor</Text>
            <ActivityIndicator size="large" color="#8B4513" style={{ marginTop: 20 }} />
          </View>
        )}

        {/* Fal bakılıyor animasyonu */}
        {loading && validationState !== 'validating' && (
          <View style={styles.loadingContainer}>
            <Animated.View
              style={{
                transform: [{ rotate: spin }, { scale: pulseValue }],
              }}
            >
              <Ionicons name="cafe" size={80} color="#8B4513" />
            </Animated.View>
            <Text style={styles.loadingText}>Falınız bakılıyor...</Text>
            <Text style={styles.loadingSubtext}>Fincanınızdaki şekiller analiz ediliyor</Text>
            <ActivityIndicator size="large" color="#8B4513" style={{ marginTop: 20 }} />
          </View>
        )}

        {/* İçerik */}
        {!selectedImage && !fortuneResult && !loading && validationState !== 'invalid' && (
          <View style={styles.welcomeContainer}>
            <Ionicons name="images" size={80} color="#8B4513" />
            <Text style={styles.welcomeText}>Fincanınızdaki sırları keşfedin</Text>
            <Text style={styles.welcomeSubtext}>Yapay zeka ile detaylı kahve falı yorumu</Text>
          </View>
        )}

        {/* Seçilen Fotoğraf */}
        {selectedImage && !fortuneResult && !loading && validationState !== 'invalid' && (
          <View style={styles.imagePreviewContainer}>
            <Image
              source={{ uri: `data:image/jpeg;base64,${selectedImage}` }}
              style={styles.imagePreview}
              resizeMode="cover"
            />
            <TouchableOpacity style={styles.removeButton} onPress={resetFortune}>
              <Ionicons name="close-circle" size={32} color="#FF6B6B" />
            </TouchableOpacity>
          </View>
        )}

        {/* Fal Sonucu */}
        {fortuneResult && (
          <View style={styles.fortuneResultContainer}>
            <Image
              source={{ uri: `data:image/jpeg;base64,${fortuneResult.image_base64}` }}
              style={styles.resultImage}
              resizeMode="cover"
            />
            <View style={styles.fortuneTextContainer}>
              <Text style={styles.fortuneText}>{fortuneResult.fortune_text}</Text>
            </View>

            {/* Paylaşım Butonları */}
            <View style={styles.shareContainer}>
              <Text style={styles.shareTitle}>Falını Paylaş</Text>
              <TouchableOpacity
                style={styles.shareMainButton}
                onPress={() => shareContent()}
              >
                <Ionicons name="share-social" size={24} color="#FFF" />
                <Text style={styles.shareMainButtonText}>Paylaş</Text>
              </TouchableOpacity>
            </View>

            {/* Yeni Fal Butonu */}
            <TouchableOpacity style={styles.newFortuneButton} onPress={resetFortune}>
              <Ionicons name="refresh" size={24} color="#FFF" />
              <Text style={styles.newFortuneButtonText}>Yeni Fal Bak</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Butonlar */}
        {!fortuneResult && !selectedImage && !loading && validationState !== 'invalid' && (
          <View style={[styles.buttonContainer, { marginBottom: bottomPadding }]}>
            <TouchableOpacity
              style={[styles.button, styles.cameraButton]}
              onPress={takePhoto}
              disabled={loading}
            >
              <Ionicons name="camera" size={28} color="#FFF" />
              <Text style={styles.buttonText}>Fotoğraf Çek</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={[styles.button, styles.galleryButton]}
              onPress={pickImage}
              disabled={loading}
            >
              <Ionicons name="images" size={28} color="#FFF" />
              <Text style={styles.buttonText}>Galeriden Seç</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Fal Bak Butonu - Sadece görsel seçildiğinde */}
        {selectedImage && !fortuneResult && !loading && validationState !== 'invalid' && (
          <View style={[styles.buttonContainer, { marginBottom: bottomPadding }]}>
            <TouchableOpacity
              style={[styles.button, styles.analyzeButton]}
              onPress={analyzeFortune}
            >
              <Ionicons name="sparkles" size={28} color="#FFF" />
              <Text style={styles.buttonText}>Falıma Bak</Text>
            </TouchableOpacity>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F1E8',
  },
  scrollContent: {
    padding: 20,
    flexGrow: 1,
  },
  header: {
    alignItems: 'center',
    marginBottom: 30,
    paddingVertical: 20,
  },
  headerTitle: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#8B4513',
    marginTop: 10,
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 5,
  },
  welcomeContainer: {
    alignItems: 'center',
    marginVertical: 40,
  },
  welcomeText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    textAlign: 'center',
    marginTop: 20,
  },
  welcomeSubtext: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
    marginTop: 10,
    paddingHorizontal: 30,
  },
  imagePreviewContainer: {
    alignItems: 'center',
    marginVertical: 20,
    position: 'relative',
  },
  imagePreview: {
    width: '100%',
    height: 400,
    borderRadius: 20,
    borderWidth: 3,
    borderColor: '#8B4513',
  },
  removeButton: {
    position: 'absolute',
    top: 10,
    right: 10,
    backgroundColor: '#FFF',
    borderRadius: 16,
  },
  fortuneResultContainer: {
    marginVertical: 20,
  },
  resultImage: {
    width: '100%',
    height: 250,
    borderRadius: 15,
    marginBottom: 20,
    borderWidth: 2,
    borderColor: '#8B4513',
  },
  fortuneTextContainer: {
    backgroundColor: '#FFF',
    borderRadius: 15,
    padding: 20,
    marginBottom: 20,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  fortuneText: {
    fontSize: 15,
    lineHeight: 24,
    color: '#333',
  },
  shareContainer: {
    backgroundColor: '#FFF',
    borderRadius: 15,
    padding: 20,
    marginBottom: 20,
  },
  shareTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#8B4513',
    marginBottom: 15,
    textAlign: 'center',
  },
  shareMainButton: {
    backgroundColor: '#4ECDC4',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 15,
    borderRadius: 15,
    gap: 10,
  },
  shareMainButtonText: {
    color: '#FFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  loadingContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 60,
    paddingHorizontal: 20,
  },
  loadingText: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#8B4513',
    marginTop: 30,
    textAlign: 'center',
  },
  loadingSubtext: {
    fontSize: 14,
    color: '#666',
    marginTop: 10,
    textAlign: 'center',
  },
  validationErrorContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    marginVertical: 40,
    paddingHorizontal: 20,
    backgroundColor: '#FFF',
    borderRadius: 20,
    padding: 30,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  validationErrorTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FF6B6B',
    marginTop: 15,
    textAlign: 'center',
  },
  validationErrorText: {
    fontSize: 15,
    color: '#666',
    marginTop: 10,
    textAlign: 'center',
    lineHeight: 22,
  },
  tryAgainButton: {
    backgroundColor: '#8B4513',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    paddingHorizontal: 24,
    borderRadius: 12,
    gap: 8,
    marginTop: 20,
  },
  tryAgainButtonText: {
    color: '#FFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  newFortuneButton: {
    backgroundColor: '#8B4513',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 15,
    borderRadius: 15,
    gap: 10,
  },
  newFortuneButtonText: {
    color: '#FFF',
    fontSize: 18,
    fontWeight: 'bold',
  },
  buttonContainer: {
    marginTop: 20,
    gap: 15,
  },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 18,
    borderRadius: 15,
    gap: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.2,
    shadowRadius: 4,
    elevation: 3,
    minHeight: 60,
  },
  cameraButton: {
    backgroundColor: '#FF6B6B',
  },
  galleryButton: {
    backgroundColor: '#4ECDC4',
  },
  analyzeButton: {
    backgroundColor: '#8B4513',
  },
  buttonText: {
    color: '#FFF',
    fontSize: 18,
    fontWeight: 'bold',
  },
});
