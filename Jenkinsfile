pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        IMAGE_NAME = "django-task-api:${BUILD_NUMBER}"
    }

    stages {
        stage('Test') {
            steps {
                bat '''
                    if not exist .venv-ci\\Scripts\\python.exe py -3 -m venv .venv-ci
                    .venv-ci\\Scripts\\python.exe -m pip install --upgrade pip
                    .venv-ci\\Scripts\\python.exe -m pip install -r requirements.txt bandit pip-audit
                    .venv-ci\\Scripts\\python.exe manage.py check
                    .venv-ci\\Scripts\\python.exe manage.py test process_api -v 2
                '''
            }
        }

        stage('Source and dependency scan') {
            steps {
                bat '''
                    .venv-ci\\Scripts\\python.exe -m bandit -ll -r config process_api
                    .venv-ci\\Scripts\\python.exe -m pip_audit -r requirements.txt
                '''
            }
        }

        stage('Build image') {
            steps {
                bat 'docker build -t %IMAGE_NAME% .'
            }
        }

        stage('Scan image') {
            steps {
                bat 'trivy image --exit-code 1 --severity HIGH,CRITICAL %IMAGE_NAME%'
            }
        }

        stage('Deployment approval') {
            steps {
                input message: "Approve deployment for build ${env.BUILD_NUMBER}?", ok: 'Approve'
            }
        }

        stage('Deployment handoff') {
            steps {
                echo 'Approval granted. Add the AWS deployment command here.'
            }
        }
    }
}
stage('Check Python') {
    steps {
        bat 'where py'
        bat 'py -3 --version'
    }
}
