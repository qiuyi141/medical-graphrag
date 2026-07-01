<template>
	<view class="container">
		<view class="header">
			<view class="title">精准档案设置</view>
			<view class="subtitle">完善信息，AI能给出更好的参考回答</view>
		</view>

		<view class="card locked">
			<view class="card-title">
				<text>同步体征</text>
				<uni-icons type="locked-filled" size="18" color="#999"></uni-icons>
			</view>
			<view class="base-info-row">
				<view class="info-cell">
					<text class="label">性别</text>
					<text class="value">{{ genderText }}</text>
				</view>
				<view class="info-cell">
					<text class="label">年龄</text>
					<text class="value">{{ baseInfo.age || '--' }}<text class="unit">岁</text></text>
				</view>
				<view class="info-cell">
					<text class="label">身高</text>
					<text class="value">{{ baseInfo.height }}<text class="unit">cm</text></text>
				</view>
				<view class="info-cell">
					<text class="label">体重</text>
					<text class="value">{{ baseInfo.weight }}<text class="unit">kg</text></text>
				</view>
			</view>
			<view class="bmi-badge" :class="bmiLevel.class">
				<text class="bmi-num">{{ bmiValue }}</text>
				<text class="bmi-status">{{ bmiLevel.text }}</text>
			</view>
		</view>
		<view class="card-title">档案细节补充</view>
		    <view class="age-setter-row">
		        <text class="setter-label">您的实际年龄</text>
		        <view class="input-group">
		            <input class="age-input" type="number" v-model="baseInfo.age" placeholder="请输入" />
		            <text class="unit-text">岁</text>
		        </view>
		    </view>

		<view class="card">
			<view class="card-title">既往病史与慢性病</view>
			<view class="tag-wrapper">
				<view v-for="item in diseaseOptions" :key="item" :class="['tag-item', isSelected(item) ? 'active' : '']"
					@click="handleTagClick(item)">
					{{ item }}
				</view>
			</view>

			<view class="input-section">
				<view class="input-label">已选病史确认（可手动微调）</view>
				<textarea class="disease-textarea" v-model="healthData.diseases_str"
					placeholder="点击上方标签自动填充，或在此详细描述您的病史..." />
			</view>
		</view>

		<view class="card">
			<view class="card-title">其他信息补充 (过敏/用药等)</view>
			<textarea class="extra-textarea" v-model="healthData.extra" placeholder="例如：对花生过敏、正在服用降压药等..." />
		</view>

		<view class="footer">
			<button class="submit-btn" @click="saveProfile">同步 AI 档案</button>
		</view>
	</view>
</template>

<script>
	import {
		BASE_URL
	} from '@/common/config.js';

	export default {
		data() {
			return {
				baseInfo: {
					height: uni.getStorageSync('user_height'),
					weight: uni.getStorageSync('user_weight'),
					userInfo: uni.getStorageSync('userInfo'),
					age: ''
				},
				healthData: {
					diseases_str: '', // 用于在输入框中显示的字符串
					extra:''
				},
				diseaseOptions: ['高血压', '糖尿病', '高尿酸/痛风', '血脂异常', '脂肪肝', '过敏性肠胃']
			};
		},
		onLoad() {
			// 页面一加载，就去问后端：这个用户以前填过什么？
			this.loadRemoteData();
		},
		computed: {
			genderText() {
				return this.baseInfo.userInfo.gender === 'M' ? '男' : '女';
			},
			bmiValue() {
				const h = this.baseInfo.height / 100;
				return (this.baseInfo.weight / (h * h)).toFixed(1);
			},
			bmiLevel() {
				const val = parseFloat(this.bmiValue);
				if (val < 18.5) return {
					text: '偏瘦',
					class: 'under'
				};
				if (val < 24) return {
					text: '正常',
					class: 'normal'
				};
				if (val < 28) return {
					text: '偏胖',
					class: 'over'
				};
				return {
					text: '肥胖',
					class: 'obese'
				};
			}
		},
		methods: {
			// 进入时加载数据
			loadRemoteData() {
				uni.request({
					url: BASE_URL + '/user/health_condition/',
					method: 'GET', // 使用 GET 获取数据
					header: {
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					success: (res) => {
						if (res.data.code === 200) {
							// 核心：解析数据库存的 JSON 字符串
							const saved = JSON.parse(res.data.data);
							// 回显到输入框
							this.baseInfo.age = saved.age || ''; // 从 JSON 中读取年龄
							this.healthData.diseases_str = saved.diseases || '';
							uni.showToast({
								title: '已同步最新档案',
								icon: 'none'
							});
						}else {
							uni.showToast({
								title: res.data.msg,
								icon: 'None'
							});
						}
					}
				});
			},
			// 判断标签是否已存在于字符串中
			isSelected(item) {
				return this.healthData.diseases_str.includes(item);
			},
			// 点击标签逻辑：填充或移除
			handleTagClick(item) {
				let list = this.healthData.diseases_str.split(/[，, ]+/).filter(s => s.trim() !== '');
				const index = list.indexOf(item);
				if (index > -1) {
					list.splice(index, 1);
				} else {
					list.push(item);
				}
				this.healthData.diseases_str = list.join('，');
			},
			// 保存档案
			saveProfile() {
				const finalCondition = {
					age: Number(this.baseInfo.age), //年龄放在首位
					bmi: this.bmiValue,
					bmi_status: this.bmiLevel.text,
					gender: this.baseInfo.userInfo.gender,
					diseases: this.healthData.diseases_str,
					extra_info: this.healthData.extra,
					update_time: new Date().getTime()
				};

				uni.request({
					url: BASE_URL + '/user/health_condition/',
					method: 'POST',
					header: {
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					data: {
						health_condition: JSON.stringify(finalCondition)
					},
					success: (res) => {
						if (res.data.code === 200) {
							uni.showToast({
								title: res.data.msg,
								icon: 'success'
							});
							setTimeout(() => uni.navigateBack(), 1500);
						} else {
							uni.showToast({
								title: res.data.msg,
								icon: 'None'
							});
						}
					},
					fail: () => {
						uni.showToast({
							title: '网络请求失败',
							icon: 'none'
						});
					}
				});
			}
		}
	}
</script>

<style lang="scss" scoped>
	.age-setter-row {
	    display: flex;
	    justify-content: space-between;
	    align-items: center;
	    padding: 10rpx 0 30rpx 0;
	
	    .setter-label {
	        font-size: 28rpx;
	        color: #666;
	    }
	
	    .input-group {
	        display: flex;
	        align-items: center;
	        background: #f5f7f9;
	        padding: 10rpx 24rpx;
	        border-radius: 16rpx;
	
	        .age-input {
	            width: 80rpx;
	            font-size: 25rpx;
	            font-weight: bold;
	            color: #2ecc71;
	            text-align: center;
	        }
	
	        .unit-text {
	            font-size: 24rpx;
	            color: #999;
	            margin-left: 10rpx;
	        }
	    }
	}
	.divider {
	    height: 1px;
	    background: #f0f0f0;
	    margin-bottom: 30rpx;
	}
	.container {
		padding: 30rpx;
		background-color: #f8fafd;
		min-height: 100vh;
	}

	.header {
		margin-bottom: 40rpx;

		.title {
			font-size: 42rpx;
			font-weight: bold;
			color: #1a1a1a;
		}

		.subtitle {
			font-size: 26rpx;
			color: #888;
			margin-top: 8rpx;
		}
	}

	.card {
		background: #ffffff;
		border-radius: 30rpx;
		padding: 36rpx;
		margin-bottom: 30rpx;
		box-shadow: 0 10rpx 30rpx rgba(0, 0, 0, 0.03);

		&.locked {
			background: linear-gradient(135deg, #ffffff 0%, #f9f9f9 100%);
			border: 1px solid #eee;
		}

		.card-title {
			display: flex;
			justify-content: space-between;
			align-items: center;
			font-size: 30rpx;
			font-weight: 700;
			color: #333;
			margin-bottom: 30rpx;
		}
	}

	.base-info-row {
		display: flex;
		justify-content: space-between;
		margin-bottom: 30rpx;

		.info-cell {
			flex: 1;
			text-align: center;

			.label {
				font-size: 24rpx;
				color: #999;
				display: block;
				margin-bottom: 10rpx;
			}

			.value {
				font-size: 34rpx;
				font-weight: 800;
				color: #222;
			}

			.unit {
				font-size: 20rpx;
				font-weight: 400;
				margin-left: 4rpx;
			}
		}
	}

	.bmi-badge {
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 16rpx;
		border-radius: 20rpx;

		&.normal {
			background: #eefaf0;
			color: #2ecc71;
		}

		&.over {
			background: #fff7e6;
			color: #f39c12;
		}

		&.obese {
			background: #fff1f0;
			color: #e74c3c;
		}

		&.under {
			background: #f0f2f5;
			color: #7f8c8d;
		}

		.bmi-num {
			font-size: 44rpx;
			font-weight: 900;
			margin-right: 12rpx;
		}

		.bmi-status {
			font-size: 24rpx;
			font-weight: bold;
		}
	}

	.tag-wrapper {
		display: flex;
		flex-wrap: wrap;
		gap: 16rpx;
		margin-bottom: 30rpx;

		.tag-item {
			padding: 14rpx 28rpx;
			background: #f1f3f5;
			color: #5c5c5c;
			border-radius: 50rpx;
			font-size: 26rpx;
			transition: all 0.3s;
			border: 1px solid transparent;

			&.active {
				background: #eafaf1;
				color: #2ecc71;
				border-color: #2ecc71;
				font-weight: bold;
			}
		}
	}

	.input-section {
		.input-label {
			font-size: 24rpx;
			color: #999;
			margin-bottom: 16rpx;
		}

		.disease-textarea {
			width: 100%;
			height: 140rpx;
			background: #f9f9f9;
			border-radius: 16rpx;
			padding: 20rpx;
			font-size: 28rpx;
			box-sizing: border-box;
		}
	}

	.extra-textarea {
		width: 100%;
		height: 180rpx;
		background: #f9f9f9;
		border-radius: 16rpx;
		padding: 24rpx;
		font-size: 28rpx;
		box-sizing: border-box;
	}

	.submit-btn {
		background: #2ecc71;
		color: #fff;
		height: 100rpx;
		line-height: 100rpx;
		border-radius: 50rpx;
		font-size: 32rpx;
		font-weight: bold;
		box-shadow: 0 10rpx 20rpx rgba(46, 204, 113, 0.2);
		margin-top: 40rpx;
		margin-bottom: 60rpx;
	}
</style>