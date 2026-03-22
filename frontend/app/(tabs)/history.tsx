import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  Image,
  ActivityIndicator,
  Alert,
  RefreshControl,
  Share,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useUser } from '../../contexts/UserContext';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Fortune {
  id: string;
  fortune_text: string;
  image_base64: string;
  created_at: string;
}

export default function HistoryScreen() {
  const { userId, isLoading: userLoading } = useUser();
  const [fortunes, setFortunes] = useState<Fortune[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  // Fal geçmişini getir
  const fetchFortunes = async () => {
    if (!userId) {
      setLoading(false);
      setRefreshing(false);
      return;
    }

    try {
      const response = await fetch(`${BACKEND_URL}/api/fortunes?user_id=${userId}`);
      if (!response.ok) throw new Error('Fal geçmişi alınamadı');
      const data = await response.json();
      setFortunes(data);
    } catch (error: any) {
      console.error('Error fetching fortunes:', error);
      Alert.alert('Hata', 'Fal geçmişi alınırken bir hata oluştu.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (userId) {
      fetchFortunes();
    }
  }, [userId]);

  // Yenileme
  const onRefresh = useCallback(() => {
    setRefreshing(true);
    fetchFortunes();
  }, [userId]);

  // Falı sil
  const deleteFortune = async (fortuneId: string) => {
    Alert.alert(
      'Falı Sil',
      'Bu falı silmek istediğinize emin misiniz?',
      [
        { text: 'İptal', style: 'cancel' },
        {
          text: 'Sil',
          style: 'destructive',
          onPress: async () => {
            try {
              const response = await fetch(`${BACKEND_URL}/api/fortunes/${fortuneId}?user_id=${userId}`, {
                method: 'DELETE',
              });
              if (!response.ok) throw new Error('Fal silinemedi');
              setFortunes(fortunes.filter((f) => f.id !== fortuneId));
              Alert.alert('Başarılı', 'Fal silindi');
            } catch (error) {
              console.error('Delete error:', error);
              Alert.alert('Hata', 'Fal silinirken bir hata oluştu.');
            }
          },
        },
      ],
      { cancelable: true }
    );
  };

  // Falı paylaş
  const shareFortune = async (fortune: Fortune) => {
    try {
      const shareText = `🔮 Kahve Falı AI ile Falım\n\n${fortune.fortune_text}\n\n📱 Kahve Falı AI ile sen de falına bak!`;
      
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

  // Fal kartı render
  const renderFortuneItem = ({ item }: { item: Fortune }) => {
    const isExpanded = expandedId === item.id;
    const date = new Date(item.created_at);
    const formattedDate = date.toLocaleDateString('tr-TR', {
      day: '2-digit',
      month: 'long',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });

    // Metni kısalt
    const truncatedText = item.fortune_text.substring(0, 150) + '...';

    return (
      <View style={styles.fortuneCard}>
        <TouchableOpacity
          onPress={() => setExpandedId(isExpanded ? null : item.id)}
          activeOpacity={0.8}
        >
          <Image
            source={{ uri: `data:image/jpeg;base64,${item.image_base64}` }}
            style={styles.fortuneImage}
            resizeMode="cover"
          />
          <View style={styles.fortuneContent}>
            <View style={styles.dateContainer}>
              <Ionicons name="time-outline" size={16} color="#666" />
              <Text style={styles.dateText}>{formattedDate}</Text>
            </View>
            <Text style={styles.fortunePreview}>
              {isExpanded ? item.fortune_text : truncatedText}
            </Text>
            <TouchableOpacity style={styles.expandButton}>
              <Text style={styles.expandButtonText}>
                {isExpanded ? 'Daha Az Göster' : 'Devamını Oku'}
              </Text>
              <Ionicons
                name={isExpanded ? 'chevron-up' : 'chevron-down'}
                size={16}
                color="#8B4513"
              />
            </TouchableOpacity>
          </View>
        </TouchableOpacity>

        {/* Aksiyon Butonları */}
        <View style={styles.actionButtons}>
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => shareFortune(item)}
          >
            <Ionicons name="share-social" size={20} color="#4ECDC4" />
            <Text style={styles.actionButtonText}>Paylaş</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={styles.actionButton}
            onPress={() => deleteFortune(item.id)}
          >
            <Ionicons name="trash" size={20} color="#FF6B6B" />
            <Text style={[styles.actionButtonText, { color: '#FF6B6B' }]}>Sil</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  };

  if (loading || userLoading) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#8B4513" />
          <Text style={styles.loadingText}>Fallar yükleniyor...</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Ionicons name="time" size={32} color="#8B4513" />
        <Text style={styles.headerTitle}>Fal Geçmişim</Text>
        <Text style={styles.headerSubtitle}>
          {fortunes.length} fal kaydı
        </Text>
      </View>

      {fortunes.length === 0 ? (
        <View style={styles.emptyContainer}>
          <Ionicons name="folder-open-outline" size={80} color="#CCC" />
          <Text style={styles.emptyText}>Henüz hiç fal baktırmadınız</Text>
          <Text style={styles.emptySubtext}>
            "Fal Bak" sekmesinden ilk falınızı baktırın
          </Text>
        </View>
      ) : (
        <FlatList
          data={fortunes}
          renderItem={renderFortuneItem}
          keyExtractor={(item) => item.id}
          contentContainerStyle={styles.listContent}
          showsVerticalScrollIndicator={false}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={onRefresh}
              tintColor="#8B4513"
              colors={['#8B4513']}
            />
          }
        />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F1E8',
  },
  header: {
    alignItems: 'center',
    paddingVertical: 20,
    paddingHorizontal: 20,
    backgroundColor: '#FFF',
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#8B4513',
    marginTop: 8,
  },
  headerSubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 4,
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 10,
    fontSize: 16,
    color: '#666',
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: 40,
  },
  emptyText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#999',
    marginTop: 20,
    textAlign: 'center',
  },
  emptySubtext: {
    fontSize: 14,
    color: '#BBB',
    marginTop: 10,
    textAlign: 'center',
  },
  listContent: {
    padding: 15,
  },
  fortuneCard: {
    backgroundColor: '#FFF',
    borderRadius: 15,
    marginBottom: 15,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  fortuneImage: {
    width: '100%',
    height: 200,
  },
  fortuneContent: {
    padding: 15,
  },
  dateContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 10,
    gap: 5,
  },
  dateText: {
    fontSize: 12,
    color: '#666',
  },
  fortunePreview: {
    fontSize: 14,
    lineHeight: 22,
    color: '#333',
    marginBottom: 10,
  },
  expandButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 5,
    paddingVertical: 8,
  },
  expandButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#8B4513',
  },
  actionButtons: {
    flexDirection: 'row',
    borderTopWidth: 1,
    borderTopColor: '#F0F0F0',
  },
  actionButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
    gap: 8,
  },
  actionButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#4ECDC4',
  },
});