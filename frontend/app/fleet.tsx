import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Alert,
  Modal,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';

// Types
interface Vessel {
  id: string;
  name: string;
  type: string;
  purchasePrice: number;
  currentValue: number;
  dailyOperationalCost: number;
  efficiency: number;
  condition: number;
  owned: boolean;
  monthlyRentCost: number;
}

interface Equipment {
  id: string;
  name: string;
  type: string;
  purchasePrice: number;
  currentValue: number;
  dailyOperationalCost: number;
  efficiency: number;
  condition: number;
  owned: boolean;
  monthlyRentCost: number;
}

interface VesselTemplate {
  name: string;
  type: string;
  purchasePrice: number;
  monthlyRentCost: number;
  dailyOperationalCost: number;
  description: string;
  capacity: string;
}

interface EquipmentTemplate {
  name: string;
  type: string;
  purchasePrice: number;
  monthlyRentCost: number;
  dailyOperationalCost: number;
  description: string;
}

const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function FleetManagement() {
  const [activeTab, setActiveTab] = useState<'vessels' | 'equipment'>('vessels');
  const [vessels, setVessels] = useState<Vessel[]>([]);
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [vesselMarket, setVesselMarket] = useState<VesselTemplate[]>([]);
  const [equipmentMarket, setEquipmentMarket] = useState<EquipmentTemplate[]>([]);
  const [modalVisible, setModalVisible] = useState(false);
  const [selectedItem, setSelectedItem] = useState<VesselTemplate | EquipmentTemplate | null>(null);
  const [loading, setLoading] = useState(false);
  const [playerMoney, setPlayerMoney] = useState(50000);

  const playerId = 'player_1';

  useEffect(() => {
    loadFleetData();
    loadMarketData();
    loadPlayerMoney();
  }, []);

  const loadFleetData = async () => {
    try {
      // Load vessels
      const vesselResponse = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/vessels/${playerId}`);
      if (vesselResponse.ok) {
        const vesselData = await vesselResponse.json();
        setVessels(vesselData);
      }

      // Load equipment
      const equipmentResponse = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/equipment/${playerId}`);
      if (equipmentResponse.ok) {
        const equipmentData = await equipmentResponse.json();
        setEquipment(equipmentData);
      }
    } catch (error) {
      console.error('Error loading fleet data:', error);
    }
  };

  const loadMarketData = async () => {
    try {
      // Load vessel market
      const vesselMarketResponse = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/market/vessels`);
      if (vesselMarketResponse.ok) {
        const vesselMarketData = await vesselMarketResponse.json();
        setVesselMarket(vesselMarketData);
      }

      // Load equipment market
      const equipmentMarketResponse = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/market/equipment`);
      if (equipmentMarketResponse.ok) {
        const equipmentMarketData = await equipmentMarketResponse.json();
        setEquipmentMarket(equipmentMarketData);
      }
    } catch (error) {
      console.error('Error loading market data:', error);
    }
  };

  const loadPlayerMoney = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state/${playerId}`);
      if (response.ok) {
        const gameState = await response.json();
        setPlayerMoney(gameState.money);
      }
    } catch (error) {
      console.error('Error loading player money:', error);
    }
  };

  const purchaseItem = async (item: VesselTemplate | EquipmentTemplate, owned: boolean) => {
    if (playerMoney < item.purchasePrice && owned) {
      Alert.alert('Insufficient Funds', `You need $${item.purchasePrice.toLocaleString()} to purchase this ${activeTab === 'vessels' ? 'vessel' : 'equipment'}.`);
      return;
    }

    setLoading(true);
    try {
      const endpoint = activeTab === 'vessels' ? 'vessels' : 'equipment';
      const itemData = {
        playerId,
        name: item.name,
        type: item.type,
        purchasePrice: owned ? item.purchasePrice : 0,
        dailyOperationalCost: item.dailyOperationalCost,
        owned: owned,
        monthlyRentCost: owned ? 0 : item.monthlyRentCost,
      };

      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(itemData),
      });

      if (response.ok) {
        // Update player money if purchased
        if (owned) {
          const newMoney = playerMoney - item.purchasePrice;
          await updatePlayerMoney(newMoney);
          setPlayerMoney(newMoney);
        }

        Alert.alert(
          'Success!', 
          `${item.name} has been ${owned ? 'purchased' : 'rented'} successfully!`
        );
        
        await loadFleetData();
        setModalVisible(false);
      } else {
        throw new Error('Failed to purchase/rent item');
      }
    } catch (error) {
      console.error('Error purchasing item:', error);
      Alert.alert('Error', 'Failed to complete transaction. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const updatePlayerMoney = async (newMoney: number) => {
    try {
      await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/game-state`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          playerId,
          money: newMoney,
          reputation: 10,
          totalContracts: 0,
          completedContracts: 0,
        }),
      });
    } catch (error) {
      console.error('Error updating player money:', error);
    }
  };

  const openPurchaseModal = (item: VesselTemplate | EquipmentTemplate) => {
    setSelectedItem(item);
    setModalVisible(true);
  };

  const getVesselIcon = (type: string) => {
    switch (type) {
      case 'support_vessel': return 'boat';
      case 'dive_support': return 'water';
      case 'survey_ship': return 'map';
      case 'rov_vessel': return 'hardware-chip';
      default: return 'boat';
    }
  };

  const getEquipmentIcon = (type: string) => {
    switch (type) {
      case 'rov': return 'hardware-chip';
      case 'diving_system': return 'water';
      case 'crane': return 'construct';
      case 'pipeline_equipment': return 'git-network';
      case 'dp_system': return 'compass';
      default: return 'build';
    }
  };

  const formatMoney = (amount: number) => {
    return `$${amount.toLocaleString()}`;
  };

  const renderFleetItem = (item: Vessel | Equipment) => (
    <View key={item.id} style={styles.fleetCard}>
      <View style={styles.fleetHeader}>
        <View style={styles.fleetInfo}>
          <Ionicons 
            name={activeTab === 'vessels' ? getVesselIcon(item.type) : getEquipmentIcon(item.type)}
            size={24} 
            color="#4CAF50" 
          />
          <Text style={styles.fleetName}>{item.name}</Text>
        </View>
        <View style={styles.ownershipBadge}>
          <Text style={[styles.ownershipText, { color: item.owned ? '#4CAF50' : '#FF9800' }]}>
            {item.owned ? 'OWNED' : 'RENTED'}
          </Text>
        </View>
      </View>
      
      <View style={styles.fleetStats}>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Value:</Text>
          <Text style={styles.statValue}>{formatMoney(item.currentValue)}</Text>
        </View>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Daily Cost:</Text>
          <Text style={styles.statValue}>{formatMoney(item.dailyOperationalCost)}</Text>
        </View>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Condition:</Text>
          <Text style={[styles.statValue, { color: item.condition > 75 ? '#4CAF50' : item.condition > 50 ? '#FF9800' : '#F44336' }]}>
            {Math.round(item.condition)}%
          </Text>
        </View>
        <View style={styles.statRow}>
          <Text style={styles.statLabel}>Efficiency:</Text>
          <Text style={styles.statValue}>{Math.round(item.efficiency * 100)}%</Text>
        </View>
      </View>
    </View>
  );

  const renderMarketItem = (item: VesselTemplate | EquipmentTemplate) => (
    <View key={item.name} style={styles.marketCard}>
      <View style={styles.marketHeader}>
        <View style={styles.marketInfo}>
          <Ionicons 
            name={activeTab === 'vessels' ? getVesselIcon(item.type) : getEquipmentIcon(item.type)}
            size={24} 
            color="#2196F3" 
          />
          <Text style={styles.marketName}>{item.name}</Text>
        </View>
        <Text style={styles.marketPrice}>{formatMoney(item.purchasePrice)}</Text>
      </View>
      
      <Text style={styles.marketDescription}>{item.description}</Text>
      
      {'capacity' in item && (
        <Text style={styles.marketCapacity}>{item.capacity}</Text>
      )}
      
      <View style={styles.marketStats}>
        <View style={styles.marketStat}>
          <Text style={styles.marketStatLabel}>Daily Cost:</Text>
          <Text style={styles.marketStatValue}>{formatMoney(item.dailyOperationalCost)}</Text>
        </View>
        <View style={styles.marketStat}>
          <Text style={styles.marketStatLabel}>Monthly Rent:</Text>
          <Text style={styles.marketStatValue}>{formatMoney(item.monthlyRentCost)}</Text>
        </View>
      </View>
      
      <TouchableOpacity 
        style={styles.purchaseButton}
        onPress={() => openPurchaseModal(item)}
      >
        <Text style={styles.purchaseButtonText}>View Options</Text>
      </TouchableOpacity>
    </View>
  );

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Fleet Management</Text>
        <View style={styles.moneyIndicator}>
          <Ionicons name="cash" size={20} color="#4CAF50" />
          <Text style={styles.moneyText}>{formatMoney(playerMoney)}</Text>
        </View>
      </View>

      {/* Tab Navigation */}
      <View style={styles.tabContainer}>
        <TouchableOpacity
          style={[styles.tab, activeTab === 'vessels' && styles.activeTab]}
          onPress={() => setActiveTab('vessels')}
        >
          <Ionicons name="boat" size={20} color={activeTab === 'vessels' ? '#4CAF50' : '#A0A6B1'} />
          <Text style={[styles.tabText, activeTab === 'vessels' && styles.activeTabText]}>
            Vessels
          </Text>
        </TouchableOpacity>
        
        <TouchableOpacity
          style={[styles.tab, activeTab === 'equipment' && styles.activeTab]}
          onPress={() => setActiveTab('equipment')}
        >
          <Ionicons name="build" size={20} color={activeTab === 'equipment' ? '#4CAF50' : '#A0A6B1'} />
          <Text style={[styles.tabText, activeTab === 'equipment' && styles.activeTabText]}>
            Equipment
          </Text>
        </TouchableOpacity>
      </View>

      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {/* Owned Fleet */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>
            Your {activeTab === 'vessels' ? 'Fleet' : 'Equipment'}
          </Text>
          
          {(activeTab === 'vessels' ? vessels : equipment).length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons 
                name={activeTab === 'vessels' ? 'boat-outline' : 'build-outline'} 
                size={48} 
                color="#A0A6B1" 
              />
              <Text style={styles.emptyStateText}>
                No {activeTab} owned yet
              </Text>
              <Text style={styles.emptyStateSubtext}>
                Purchase or rent from the market below
              </Text>
            </View>
          ) : (
            (activeTab === 'vessels' ? vessels : equipment).map(renderFleetItem)
          )}
        </View>

        {/* Market */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>
            {activeTab === 'vessels' ? 'Vessel' : 'Equipment'} Market
          </Text>
          
          {(activeTab === 'vessels' ? vesselMarket : equipmentMarket).map(renderMarketItem)}
        </View>
      </ScrollView>

      {/* Purchase Modal */}
      <Modal
        animationType="slide"
        transparent={true}
        visible={modalVisible}
        onRequestClose={() => setModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            {selectedItem && (
              <>
                <View style={styles.modalHeader}>
                  <Text style={styles.modalTitle}>{selectedItem.name}</Text>
                  <TouchableOpacity onPress={() => setModalVisible(false)}>
                    <Ionicons name="close" size={24} color="#A0A6B1" />
                  </TouchableOpacity>
                </View>
                
                <Text style={styles.modalDescription}>{selectedItem.description}</Text>
                
                <View style={styles.optionContainer}>
                  <View style={styles.option}>
                    <Text style={styles.optionTitle}>Purchase</Text>
                    <Text style={styles.optionPrice}>{formatMoney(selectedItem.purchasePrice)}</Text>
                    <Text style={styles.optionDescription}>Own permanently, full control</Text>
                    <TouchableOpacity
                      style={[styles.optionButton, { backgroundColor: '#4CAF50' }]}
                      onPress={() => purchaseItem(selectedItem, true)}
                      disabled={loading}
                    >
                      <Text style={styles.optionButtonText}>
                        {loading ? 'Processing...' : 'Purchase'}
                      </Text>
                    </TouchableOpacity>
                  </View>
                  
                  <View style={styles.option}>
                    <Text style={styles.optionTitle}>Rent</Text>
                    <Text style={styles.optionPrice}>{formatMoney(selectedItem.monthlyRentCost)}/month</Text>
                    <Text style={styles.optionDescription}>Lower upfront cost, flexible</Text>
                    <TouchableOpacity
                      style={[styles.optionButton, { backgroundColor: '#FF9800' }]}
                      onPress={() => purchaseItem(selectedItem, false)}
                      disabled={loading}
                    >
                      <Text style={styles.optionButtonText}>
                        {loading ? 'Processing...' : 'Rent'}
                      </Text>
                    </TouchableOpacity>
                  </View>
                </View>
              </>
            )}
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0A0E1A',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#1A2332',
    borderBottomWidth: 1,
    borderBottomColor: '#2A3441',
  },
  headerTitle: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  moneyIndicator: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#2A3441',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
  },
  moneyText: {
    color: '#4CAF50',
    fontWeight: 'bold',
    marginLeft: 4,
  },
  tabContainer: {
    flexDirection: 'row',
    paddingHorizontal: 20,
    paddingTop: 16,
  },
  tab: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 12,
    borderBottomWidth: 2,
    borderBottomColor: 'transparent',
  },
  activeTab: {
    borderBottomColor: '#4CAF50',
  },
  tabText: {
    marginLeft: 8,
    fontSize: 16,
    color: '#A0A6B1',
  },
  activeTabText: {
    color: '#4CAF50',
    fontWeight: 'bold',
  },
  scrollView: {
    flex: 1,
  },
  section: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 16,
    marginTop: 16,
  },
  emptyState: {
    alignItems: 'center',
    paddingVertical: 40,
  },
  emptyStateText: {
    fontSize: 18,
    color: '#A0A6B1',
    marginTop: 16,
  },
  emptyStateSubtext: {
    fontSize: 14,
    color: '#757575',
    marginTop: 8,
  },
  fleetCard: {
    backgroundColor: '#1A2332',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  fleetHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  fleetInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  fleetName: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginLeft: 12,
    flex: 1,
  },
  ownershipBadge: {
    backgroundColor: '#2A3441',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
  },
  ownershipText: {
    fontSize: 12,
    fontWeight: 'bold',
  },
  fleetStats: {
    marginTop: 8,
  },
  statRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 14,
    color: '#A0A6B1',
  },
  statValue: {
    fontSize: 14,
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  marketCard: {
    backgroundColor: '#1A2332',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#2A3441',
  },
  marketHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  marketInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  marketName: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginLeft: 12,
    flex: 1,
  },
  marketPrice: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#2196F3',
  },
  marketDescription: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 8,
    lineHeight: 20,
  },
  marketCapacity: {
    fontSize: 12,
    color: '#757575',
    marginBottom: 12,
    fontStyle: 'italic',
  },
  marketStats: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 16,
  },
  marketStat: {
    flex: 1,
  },
  marketStatLabel: {
    fontSize: 12,
    color: '#A0A6B1',
  },
  marketStatValue: {
    fontSize: 14,
    color: '#FFFFFF',
    fontWeight: 'bold',
  },
  purchaseButton: {
    backgroundColor: '#2196F3',
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  purchaseButtonText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  modalContent: {
    backgroundColor: '#1A2332',
    margin: 20,
    borderRadius: 16,
    padding: 20,
    width: '90%',
    maxWidth: 400,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    flex: 1,
  },
  modalDescription: {
    fontSize: 14,
    color: '#A0A6B1',
    marginBottom: 20,
    lineHeight: 20,
  },
  optionContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  option: {
    flex: 1,
    backgroundColor: '#2A3441',
    padding: 16,
    borderRadius: 12,
  },
  optionTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  optionPrice: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#4CAF50',
    marginBottom: 8,
  },
  optionDescription: {
    fontSize: 12,
    color: '#A0A6B1',
    marginBottom: 16,
  },
  optionButton: {
    paddingVertical: 10,
    borderRadius: 8,
    alignItems: 'center',
  },
  optionButtonText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
  },
});