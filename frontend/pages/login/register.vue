<template>
	<view class="register-container">
		<view class="header">
			<text class="title">新用户注册</text>
		</view>

		<view class="form-area">
			<view class="input-item">
				<input type="text" v-model="regForm.account" placeholder="手机号" />
			</view>

			<view class="input-item">
				<input type="password" v-model="regForm.password" placeholder="密码" />
			</view>

			<view class="input-item">
				<input type="password" v-model="regForm.confirmPassword" placeholder="再次输入密码" />
			</view>

			<button class="reg-btn" @click="handleRegister">立即注册</button>

			<view class="footer" @click="goBack">
				<text>已有账号？去登录</text>
			</view>
		</view>
	</view>
</template>

<script>
	import { BASE_URL } from '@/common/config.js';
	export default {
		data() {
			return {
				regForm: {
					account: '',
					password: '',
					confirmPassword: ''
				}
			};
		},
		methods: {
			handleRegister() {
				const {
					account,
					password,
					confirmPassword
				} = this.regForm;
				// 1. 非空校验
				if (!account.trim() || !password.trim() || !confirmPassword.trim()) {
					return uni.showToast({
						title: '请完善注册信息',
						icon: 'none'
					});
				}
				// 2. 手机号格式校验 (正则表达式：1开头，后面跟10位数字)
				const phoneReg = /^1[3-9]\d{9}$/;
				if (!phoneReg.test(account)) {
					return uni.showToast({
						title: '请输入正确的11位手机号',
						icon: 'none'
					});
				}
				// 3. 密码长度校验
				if (password.length < 6) {
					return uni.showToast({
						title: '密码长度不能少于6位',
						icon: 'none'
					});
				}
				// 4. 密码一致性校验
				if (password !== confirmPassword) {
					return uni.showToast({
						title: '两次输入的密码不一致',
						icon: 'none'
					});
				}
				// --- 校验通过，发起网络请求 ---
				uni.showLoading({
					title: '注册中...'
				});
				// 发起请求
				uni.request({
				    url:  BASE_URL + '/user/register/',
				    method: 'POST',
				    data: {
				        phone: account,
				        password: password,
				        username: '用户' + account.substring(7) // 截取手机后四位作为临时名
				    },
				    success: (res) => {
				        uni.hideLoading();
				        // Django 返回的 JsonResponse 
				        if (res.data.code === 200) {
				            uni.showToast({
				                title: '注册成功',
				                icon: 'success',
				                duration: 1500,
								// 返回到上一个界面：登录界面
				                success: () => {
				                    setTimeout(() => { uni.navigateBack(); }, 1500);
				                }
				            });
				        } else {
				            // 显示后端返回的错误信息（如：手机号已注册）
				            uni.showToast({
				                title: res.data.msg || '注册失败',
				                icon: 'none'
				            });
				        }
				    }
				});
			},
			goBack() {
				uni.navigateBack();
			}
		}
	};
</script>

<style lang="scss">
	.register-container {
		padding: 60rpx;

		.header {
			margin: 80rpx 0;

			.title {
				font-size: 44rpx;
				font-weight: bold;
			}
		}

		.input-item {
			border-bottom: 1px solid #eee;
			margin-bottom: 40rpx;
			padding: 20rpx 0;

			input {
				width: 100%;
			}
		}

		.reg-btn {
			background-color: #4cd964; // 注册按钮通常用绿色区分
			color: white;
			border-radius: 50rpx;
			margin-top: 60rpx;
		}

		.footer {
			text-align: center;
			margin-top: 40rpx;
			font-size: 26rpx;
			color: #007aff;
		}
	}
</style>