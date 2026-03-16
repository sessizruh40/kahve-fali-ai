import React, { useState } from 'react';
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
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import * as ImagePicker from 'expo-image-picker';
import { Ionicons } from '@expo/vector-icons';
import * as Sharing from 'expo-sharing';
import * as FileSystem from 'expo-file-system';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function FortuneScreen() {
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [fortuneResult, setFortuneResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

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
        allowsEditing: true,
        aspect: [3, 4],
        quality: 0.8,
        base64: true,
      });

      if (!result.canceled && result.assets[0].base64) {
        setSelectedImage(result.assets[0].base64);
        setFortuneResult(null);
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
        allowsEditing: true,
        aspect: [3, 4],
        quality: 0.8,
        base64: true,
      });

      if (!result.canceled && result.assets[0].base64) {
        setSelectedImage(result.assets[0].base64);
        setFortuneResult(null);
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
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Fal oluşturulamadı');
      }

      const data = await response.json();
      setFortuneResult(data);
    } catch (error: any) {
      console.error('Fortune analysis error:', error);
      Alert.alert('Hata', error.message || 'Fal bakılırken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  };

  // Paylaş
  const shareContent = async (platform?: string) => {
    if (!fortuneResult) return;

    try {
      const shareText = `🔮 Kahve Falı AI ile Falım\n\n${fortuneResult.fortune_text}\n\n📱 Kahve Falı AI ile sen de falına bak!`;

      if (platform === 'whatsapp') {
        await Sharing.shareAsync('', {
          mimeType: 'text/plain',
          dialogTitle: shareText,
        });
      } else if (platform === 'instagram') {
        await Sharing.shareAsync('', {
          mimeType: 'text/plain',
          dialogTitle: shareText,
        });
      } else {
        // Genel paylaşım
        if (await Sharing.isAvailableAsync()) {
          await Sharing.shareAsync('', {
            mimeType: 'text/plain',
            dialogTitle: shareText,
          });
        }
      }
    } catch (error) {
      console.error('Share error:', error);
      Alert.alert('Hata', 'Paylaşım sırasında bir hata oluştu.');
    }
  };

  // Yeni fal için sıfırla
  const resetFortune = () => {
    setSelectedImage(null);
    setFortuneResult(null);
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollContent}>
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="cafe" size={40} color="#8B4513" />
          <Text style={styles.headerTitle}>Kahve Falı AI</Text>
          <Text style={styles.headerSubtitle}>Gemini 2.0 Flash ile Türkçe Fal</Text>
        </View>

        {/* İçerik */}
        {!selectedImage && !fortuneResult && (
          <View style={styles.welcomeContainer}>
            <Ionicons name="images" size={80} color="#8B4513" />
            <Text style={styles.welcomeText}>Kahve fincanınızın fotoğrafını çekin veya yükleyin</Text>
            <Text style={styles.welcomeSubtext}>Yapay zeka detaylı fal yorumunuzu hazırlayacak</Text>
          </View>
        )}

        {/* Seçilen Fotoğraf */}
        {selectedImage && !fortuneResult && (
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
              <View style={styles.shareButtons}>
                <TouchableOpacity
                  style={styles.shareButton}
                  onPress={() => shareContent('whatsapp')}
                >
                  <Ionicons name="logo-whatsapp" size={28} color="#25D366" />
                  <Text style={styles.shareButtonText}>WhatsApp</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.shareButton}
                  onPress={() => shareContent('instagram')}
                >
                  <Ionicons name="logo-instagram" size={28} color="#E4405F" />
                  <Text style={styles.shareButtonText}>Instagram</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.shareButton}
                  onPress={() => shareContent()}
                >
                  <Ionicons name="share-social" size={28} color="#8B4513" />
                  <Text style={styles.shareButtonText}>Diğer</Text>
                </TouchableOpacity>
              </View>
            </View>

            {/* Yeni Fal Butonu */}
            <TouchableOpacity style={styles.newFortuneButton} onPress={resetFortune}>
              <Ionicons name="refresh" size={24} color="#FFF" />
              <Text style={styles.newFortuneButtonText}>Yeni Fal Bak</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Butonlar */}
        {!fortuneResult && (
          <View style={styles.buttonContainer}>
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

            {selectedImage && (
              <TouchableOpacity
                style={[styles.button, styles.analyzeButton]}
                onPress={analyzeFortune}
                disabled={loading}
              >
                {loading ? (
                  <ActivityIndicator color="#FFF" size="small" />
                ) : (
                  <Ionicons name="sparkles" size={28} color="#FFF" />
                )}
                <Text style={styles.buttonText}>
                  {loading ? 'Fal Bakılıyor...' : 'Falıma Bak'}
                </Text>
              </TouchableOpacity>
            )}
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
  shareButtons: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  shareButton: {
    alignItems: 'center',
    padding: 10,
  },
  shareButtonText: {
    fontSize: 12,
    color: '#666',
    marginTop: 5,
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
    paddingVertical: 16,
    borderRadius: 15,
    gap: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.2,
    shadowRadius: 4,
    elevation: 3,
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